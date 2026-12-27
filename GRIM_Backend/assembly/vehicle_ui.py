"""The vehicle's parts list and the settings of the selected part.

The form/model stays the single authority for response mappings, membership and
validation. These controls show that state as one list of parts: the body, wings,
and the points and lines that were placed from CSVs.
"""
from __future__ import annotations

import csv
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from .model import (
    FEATURE_RECIPE_SUFFIX, POINT_PLACEMENT_COLUMNS, SURFACE_MESH_SUFFIXES,
    _path_key, is_estimate, response_summary,
)
from .gaps import is_ring_pair, response_traits, ring_problem, sort_pair
from .line_points import point_columns, unreadable_letters
from .wings import normalize_wings, wing_problem

GOOD, TODO = "#22a45a", "#d97706"
REVIEW = ("review", "")
DIFFERENCES = {"difference", "parts only"}      # traits of a response that holds only what is added


@dataclass(frozen=True)
class VehiclePart:
    kind: str           # body, wing, piece (solved in 3-D), ring (a gap around the body), point or line
    name: str           # name of a wing, piece or ring, or dataset_id; "" for the body or an unread CSV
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


def vehicle_files(dropped):
    """Those of the dropped files that can be something on this tab."""

    return [
        url.toLocalFile() for url in dropped.urls()
        if url.isLocalFile() and url.toLocalFile().casefold().endswith(
            (".grim", ".csv", ".geo", FEATURE_RECIPE_SUFFIX, *SURFACE_MESH_SUFFIXES))]


def _same_file(one, other):
    """Whether two paths name one file. On Windows they can differ in slashes and capitals."""

    return one == other or bool(one and other) and _path_key(Path(one)) == _path_key(Path(other))


def copy_dropped(event):
    """Accept dropped files, and leave them where they are.

    While Shift is held, Explorer proposes to move them, and removes its own if that is accepted.
    Qt keeps to the move where the source allows nothing else. Such files are refused.
    """

    from PySide6.QtCore import Qt
    event.setDropAction(Qt.DropAction.CopyAction)
    event.setAccepted(event.dropAction() != Qt.DropAction.MoveAction)


def placement_kind(path):
    """What a CSV holds, by its first row: "point" placements with their responses named, the
    points of a "line" part, or "" for anything else."""

    try:
        with open(path, encoding="utf-8-sig", newline="") as stream:
            columns = tuple(cell.strip() for cell in next(csv.reader(stream), ()))
    except UnicodeDecodeError:
        raise ValueError(unreadable_letters(path)) from None
    except (OSError, ValueError, csv.Error):
        return ""
    return "point" if columns == POINT_PLACEMENT_COLUMNS else "line" if point_columns(columns) else ""


def _short_names(paths):
    return _short_list(Path(path).name for path in paths)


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
        self.coordinate_units.setCurrentIndex(self.coordinate_units.findData("inches"))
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
        # As wide as the panel: a long name is cut off, not the buttons beside it.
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
            QAbstractItemView, QHBoxLayout, QHeaderView, QMenu, QPushButton, QTableWidget,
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
        table.setToolTip("Click a part to see its settings. Uncheck Use to leave it out.")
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
            "piece": menu.addAction("Inlet or other 3-D part…", self._add_piece),
            "line": menu.addAction("Line expansion (gap, seam, door)…", lambda: self._add_line()),
            "point": menu.addAction("Points from CSV…", lambda: self._import_points()),
        }
        menu.addSeparator()
        self.add_part_actions["point by hand"] = menu.addAction("Points by hand…", self._add_points_by_hand)
        self.add_part_button.setMenu(menu)
        row.addWidget(self.add_part_button)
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
        for kind in ("body", "wing", "piece", "ring", "point", "line", "review"):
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
        """Settings of one point or line feature; returns the More options section of the points."""

        from PySide6.QtWidgets import (
            QCheckBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
        )
        from GRIM_Backend.ui.no_wheel import NoWheelComboBox

        from .line_dialog import CSV_FILTER, FLIP_HINT, FLIP_TEXT, MIRROR_TEXT
        from .line_table import LineTable

        page = layout.parentWidget()
        host = QWidget(page)
        form = QFormLayout(host)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        points = None
        if kind == "line":
            points = picker_type(caption="Choose the CSV with the points", file_filter=CSV_FILTER, parent=host)
            points.edit.setPlaceholderText("Choose the CSV with the points")
            points.setToolTip("The points that the 2-D response is expanded along.")
            points.editing_finished.connect(self._part_points_chosen)
            form.addRow("Points CSV:", points)
        response = picker_type(
            caption="Choose the response of this feature",
            file_filter="GRIM response (*.grim);;All files (*)", allow_loaded_dataset=True, parent=host)
        response.setToolTip("What this feature adds: its installed response minus the clean skin's.")
        response.editing_finished.connect(lambda: self._part_response_chosen(kind))
        form.addRow("2-D response:" if kind == "line" else "Response file:", response)
        placement = QLabel(host)
        placement.setWordWrap(True)
        single = QPushButton("Choose which…", host)
        single.setToolTip("Leave out single placements of this part.")
        single.clicked.connect(self._choose_single_placements)
        row = QHBoxLayout()
        row.addWidget(placement, 1)
        row.addWidget(single)
        edit = None
        if kind == "point":
            edit = QPushButton("Edit…", host)
            edit.setToolTip("Change positions and directions in a table.")
            edit.clicked.connect(self._edit_selected_points)
            row.addWidget(edit)
        form.addRow("Placement:", row)
        notice, fix = QLabel(host), QPushButton(host)       # what to correct, and the way to do it
        notice.setWordWrap(True)
        notice.setStyleSheet(f"color: {TODO};")
        fix.clicked.connect(lambda: self._fix_placements(kind))
        form.addRow(notice)                 # alone, as only then its row is as high as its text
        form.addRow("", fix)
        mirror = QCheckBox(MIRROR_TEXT, host)
        mirror.setToolTip(
            f"Adds the mirror image of each {kind}, x → −x. A {kind} on the center line, or one "
            "whose other side is in the CSV too, still counts once.")
        mirror.toggled.connect(lambda on: self._change_part_settings(kind, mirror=on))
        boxes = QVBoxLayout()
        boxes.addWidget(mirror)
        form.addRow("", boxes)
        flip = lines = None
        if kind == "line":
            flip = QCheckBox(FLIP_TEXT, host)
            flip.setToolTip(FLIP_HINT)
            flip.toggled.connect(lambda on: self._change_part_settings(kind, flip_drawing=on))
            boxes.addWidget(flip)
            lines = LineTable(host)
            form.addRow(lines)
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
        more = unread = None
        if kind == "point":
            more = more_section("More options", page, expanded=False)
            layout.addWidget(more)
        else:
            unread = QLabel("The lines of this vehicle can't be read. Remove them, and add them again from "
                            "their CSVs.", page)
            unread.setWordWrap(True)
            layout.addWidget(unread)
        layout.addStretch(1)
        if not hasattr(self, "vehicle_feature_controls"):
            self.vehicle_feature_controls = {}
        self.vehicle_feature_controls[kind] = {
            "form": host, "csv": points, "response": response, "placement": placement, "edit": edit,
            "single": single, "notice": notice, "fix": fix, "mirror": mirror, "flip": flip, "lines": lines,
            "model": model, "info": info, "advanced": more, "unread": unread,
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
            "piece": [piece["name"] for piece in self.model.values.pieces],
            "ring": [ring["name"] for ring in self.model.values.rings],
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
        for piece in values.pieces:
            parts.append(VehiclePart(
                "piece", piece["name"], piece["name"], "in place", Path(piece["response"]).name or "Choose file…",
                piece["response"], 2 if piece["enabled"] else 0, problems.get(("piece", piece["name"]), "")))
        for ring in values.rings:
            chosen = ring["with_gap"] or ring["without_gap"]
            parts.append(VehiclePart(
                "ring", ring["name"], ring["name"], "all around", Path(chosen).name or "Choose file…",
                "\n".join(filter(None, (ring["with_gap"], ring["without_gap"]))),
                2 if ring["enabled"] else 0, problems.get(("ring", ring["name"]), "")))
        for kind, ids, instances, excluded, source, mapping in (
            ("point", self.model.point_dataset_ids, self.model.point_instances,
             values.excluded_point_placement_ids, self.point_csv_picker.path(), self.point_mapping),
            ("line", self.model.line_dataset_ids, self.model.line_instances,
             values.excluded_line_ids, values.line_locations_csv, self.line_mapping),
        ):
            if source and not ids:
                parts.append(VehiclePart(
                    kind, "", f"{kind.title()}s", "not read", Path(source).name,
                    source, None, problems.get((kind, ""), "")))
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
        if kind == "wing":
            wing = self._wing_record(name)
            if wing is not None:
                self.wing_page.set_wing(wing)
        elif kind == "ring":
            ring = self._ring_record(name)
            if ring is not None:
                self.ring_page.set_ring(ring, base_dir=self.model.values.base_dir)
        elif kind == "piece":
            piece = self._piece_record(name)
            if piece is not None:
                self.piece_page.set_piece(piece, self.model.piece_problem(piece))
        elif kind in ("point", "line"):
            self._refresh_feature_page(kind, name, part, unlocked)

    def _refresh_feature_page(self, kind, name, part, unlocked):
        from .model import response_brief, response_summary
        controls = self.vehicle_feature_controls[kind]
        controls["form"].setVisible(bool(name))
        if kind == "line":
            controls["unread"].setVisible(not name)
        elif not name:
            controls["advanced"].header.setChecked(True)
        if not name:
            return
        mapping = self.point_mapping if kind == "point" else self.line_mapping
        if not controls["response"].edit.hasFocus() or controls["response"].path() != part.source:
            controls["response"].set_path(part.source)
        summary = response_summary(part.source, base_dir=self.model.values.base_dir) if part.source else ""
        controls["info"].setToolTip(summary)
        controls["info"].setText(
            response_brief(summary) if summary else
            "Choose this feature's installed response minus the clean skin's. "
            + ("It needs VV, HH and cross-pol." if kind == "point" else "It needs TE and TM from a 2-D solve."))
        if kind == "line" and part.source and "whole" in response_traits(
                part.source, base_dir=self.model.values.base_dir):
            controls["info"].setText(
                "Check: this file is a whole 2-D solution, not a difference, so the line reads far too "
                "strong. Subtract the solution without the gap: + Add part → Line expansion… does it when "
                "you choose this file.")
        counted = f"{part.placed} point{'' if part.placed == '1' else 's'}" if kind == "point" else part.placed
        settings = mapping.response_settings().get(name, {})
        instances = self.model.point_instances if kind == "point" else self.model.line_instances
        members = [instance[0] for instance in instances if instance[1] == name]
        images = len(set(members) & set(self.model.mirrored_instance_ids(kind)))
        if images:
            counted += f", {images} of them {'a mirror image' if images == 1 else 'mirror images'}"
        elif settings.get("mirror", False) and members:
            counted += ", the same on both sides already"
        for box, key in ((controls["mirror"], "mirror"), (controls["flip"], "flip_drawing")):
            if box is not None:
                box.blockSignals(True)
                box.setChecked(settings.get(key, False))
                box.blockSignals(False)
                box.setEnabled(unlocked)
        offsets = self.surface_offsets().get((kind, name))
        if kind == "line":
            self._list_lines(controls["lines"], name, settings, offsets)
            points = self.line_source(name)
            if not controls["csv"].edit.hasFocus():
                controls["csv"].set_path(points)
                controls["csv"].edit.setToolTip(points)
            controls["csv"].setEnabled(unlocked)
        else:
            source = self.point_csv_picker.path()
            if Path(source).parent != self._draft_path.parent:
                counted += f", from {Path(source).name}"
            controls["placement"].setToolTip(source)
            controls["edit"].setEnabled(unlocked)
        changed = kind == "line" and name in self.changed_line_sources()
        loose = offsets is not None and self._off_surface((kind, name))
        if offsets is not None and not loose:
            counted += ", on the surface"
        controls["placement"].setText(counted)
        controls["single"].setVisible(len(members) > 1)
        near = loose and abs(offsets.off).max() <= self._body_skin().near
        controls["notice"].setText(
            f"{Path(self.line_source(name)).name} was changed after it was read." if changed else
            f"{loose[:1].upper()}{loose[1:]}. The build accepts up to {self._surface_limit_words()}." if loose else "")
        controls["notice"].setVisible(bool(changed or loose))
        controls["fix"].setText("Read it again" if changed else "Move onto the surface")
        controls["fix"].setVisible(bool(changed or near))
        controls["fix"].setEnabled(unlocked)
        if kind == "point":
            controls["model"].setCurrentIndex(0 if settings.get("one_sided", True) else 1)
        else:
            controls["model"].setText(mapping._model_buttons[name].text())
            controls["model"].setToolTip(mapping._model_buttons[name].toolTip())

    def _list_lines(self, table, name, settings, offsets):
        """Where each line of the part starts and ends, those in use; a mirror image is not listed."""

        from .model import UNIT_SCALE_M
        from .vehicle_builder import placed_lines
        values = self.model.values
        scale = UNIT_SCALE_M.get(values.coordinate_units)
        off = None if offsets is None or not scale else dict(zip(offsets.ids, offsets.off / scale))
        table.set_lines(
            placed_lines(values, name), values.coordinate_units, flipped=settings.get("flip_drawing", False),
            left_out=values.excluded_line_ids, off=off, limit=self._surface_limit_m() / scale if scale else 0.0)

    def _part_points_chosen(self):
        """Another CSV for the lines of the selected part. One is always kept."""

        kind, name = self._selected_part
        if kind != "line" or not name:
            return
        picker, before = self.vehicle_feature_controls["line"]["csv"], self.line_source(name)
        path = picker.path()
        try:
            if path and not _same_file(path, before):
                self.use_line_points(name, path)
        except Exception as exc:
            picker.set_path(before)
            self._show_error(str(exc))
        else:
            picker.set_path(self.line_source(name))

    def _fix_placements(self, kind):
        """What the button beside the warning of a point or line part does."""

        selected, name = self._selected_part
        if selected != kind or not name:
            return
        try:
            if kind == "line" and name in self.changed_line_sources():
                self.use_line_points(name, self.line_source(name))
            else:
                self.move_onto_surface(kind, name)
        except Exception as exc:
            self._show_error(str(exc))

    # ---- on the surface or not ---------------------------------------------

    def event(self, event):
        """The CSV of a line may have been changed in another program when the window is used again."""

        from PySide6.QtCore import QEvent, QTimer
        if event.type() == QEvent.WindowActivate and hasattr(self, "build_button") and (
                self.changed_line_sources() != self._changed_sources):
            QTimer.singleShot(0, self._update_workflow_readiness)
        return super().event(event)

    def surface_offsets(self):
        """How far the parts were off the surface when the vehicle was drawn, while that still holds."""

        return self._offsets if self._preview_is_current else {}

    def _surface_limit_words(self):
        from .line_points import distance_words

        return distance_words(self._surface_limit_m(), self.model.values.coordinate_units)

    def _off_surface(self, key):
        """What to say about a part that is off the surface, or ""."""

        offsets = self.surface_offsets().get(key)
        if offsets is None or self._validated_plan_current:
            return ""
        return offsets.words(key[0], part_label(key[1]), self._surface_limit_m(), self.model.values.coordinate_units)

    def _placement_problems(self):
        """(part key, what to do) for points and lines off the surface, or whose CSV was changed."""

        found = {key: text for key in self.surface_offsets() if (text := self._off_surface(key))}
        self._changed_sources = self.changed_line_sources()
        for name in self._changed_sources:
            found["line", name] = (f"read {Path(self.line_source(name)).name} again for {part_label(name)}, "
                                   "it was changed")
        return list(found.items())

    def loose_places(self):
        """Where the points and lines of the drawn vehicle are too far off the surface, in meters."""

        limit = self._surface_limit_m()
        return [offsets.places[number] for offsets in self.surface_offsets().values()
                for number in offsets.beyond(limit)]

    def placements_on_surface(self):
        """Whether all points and lines of the drawn vehicle are on the surface; None if not known."""

        return not self.loose_places() if self.surface_offsets() else None

    def turned_lines(self, name, line_ids):
        """Which of the prepared lines run backward: flipped ones, and mirror images of the others."""

        flipped = self.model.values.line_response_settings.get(name, {}).get("flip_drawing", False)
        placed = {instance[0] for instance in self.model.line_instances}
        return [flipped != (line_id not in placed) for line_id in line_ids]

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
        if changes.keys() & {"mirror", "flip_drawing"}:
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
        elif kind == "ring":
            self.ring_page.pickers["with_gap"]._browse()
        elif kind == "piece":
            self.piece_page.picker._browse()
        elif name:
            self.vehicle_feature_controls[kind]["response"]._browse()

    def _edit_selected_points(self):
        kind, dataset_id = self._selected_part
        if self.job_is_running() or self._placement_editors or kind != "point":
            return
        self._edit_points()
        editor = self._placement_editors.get("point")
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
        elif part.kind == "ring":
            self._ring_record(part.name)["enabled"] = included
        elif part.kind == "piece":
            self._piece_record(part.name)["enabled"] = included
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
            elif kind == "ring":
                self.model.values.rings = [r for r in self.model.values.rings if r["name"] != name]
                self._wings_changed()
            elif kind == "piece":
                self.model.values.pieces = [p for p in self.model.values.pieces if p["name"] != name]
                self._wings_changed()
            elif name:
                self.remove_vehicle_feature(kind, name)
            else:
                self._clear_placement_csv(kind)
        except Exception as exc:
            self._show_error(str(exc))

    # ---- the body from the PO solver ---------------------------------------

    def use_solved_body(self, solved):
        """Take a response that the PO solver wrote, and its mesh, as the vehicle's body.

        ``solved`` holds the paths ``response`` and ``mesh``, the ``units`` of the mesh and
        ``flip_normals``. The mesh is empty when it was not found; that of another body goes then.
        """

        try:
            self._ensure_vehicle_editable()
        except ValueError as exc:
            self._show_error(str(exc))
            return False
        before, name = self.base_picker.path(), Path(solved["response"]).name
        if not self._may_replace_body(solved["response"]):
            return False
        if not (solved["mesh"] or _same_file(before, solved["response"])) and self.surface_picker.path():
            self.surface_picker.set_path("")
            self._surface_path_changed()
        if solved["mesh"]:
            self.surface_units.setCurrentIndex(self.surface_units.findData(solved["units"]))
            self.flip_normals.setChecked(bool(solved["flip_normals"]))
            if self.surface_picker.path() != solved["mesh"]:
                self.surface_picker.set_path(solved["mesh"])
                self._surface_path_changed()
        # The file records where the nose is, and earlier choices of looks may not fit.
        self.nose_azimuth.clear()
        for control in self.study_fields.values():
            control.clear()
        self.base_picker.set_path(solved["response"])
        self._base_path_changed()
        self.show_part("body")
        self._announce(f"{name} from the PO solver is the body of this vehicle now." + (
            "" if self.surface_picker.path() else " Its mesh was not found. Choose it as the surface mesh."))
        return True

    def _may_replace_body(self, response):
        """Ask before another body goes."""

        from PySide6.QtWidgets import QMessageBox
        before = self.base_picker.path()
        return before == "" or _same_file(before, response) or QMessageBox.question(
            self, "Replace the body?",
            f"The body of this vehicle is {Path(before).name}. Use {Path(response).name} instead? "
            "The other parts stay.") == QMessageBox.StandardButton.Yes

    def _body_or_part(self, response, *, on_body):
        """Whether a 3-D response is the "body" or a "part", or "" to leave it.

        Asked where the file does not tell: it can be the whole body, or only what a part adds.
        """

        from PySide6.QtWidgets import QMessageBox
        before, name = self.base_picker.path(), Path(response).name
        difference = bool(response_traits(response) & DIFFERENCES)
        if not difference and (on_body or not before or _same_file(before, response) or is_estimate(response)):
            return "body" if self._may_replace_body(response) else ""
        question = QMessageBox(self)
        question.setWindowTitle("Body or part?")
        question.setText(f"{name} is one response less another, so it may hold only what a part adds."
                         if difference else f"Is {name} the whole body, or only what a part adds?")
        question.setInformativeText(
            "" if difference else "What a part adds, such as an inlet, is the response with it less the one "
            "without it.")
        part = question.addButton("Add as a part", QMessageBox.AcceptRole)
        body = question.addButton("Replace the body" if before else "Use as the body", QMessageBox.DestructiveRole)
        question.addButton(QMessageBox.Cancel)
        question.exec()
        return {part: "part", body: "body"}.get(question.clickedButton(), "")

    # ---- files dropped on the tab -------------------------------------------

    def part_at(self, place):
        """The part whose row of the list is at this place on the screen."""

        table = self.parts_table
        place = table.viewport().mapFromGlobal(place)
        row = table.rowAt(place.y()) if table.viewport().rect().contains(place) else -1
        return self._shown_parts[row].key if 0 <= row < len(self._shown_parts) else None

    def use_files(self, files, part=None):
        """Take files as the surface mesh, points, lines, a wing, the body or responses.

        A vehicle file is opened, and then the only one that is used. ``part`` is the one that a
        response file was dropped on, if any.
        """

        try:
            if self._active_kind in ("preview", "build") or self._placement_editors:
                self._ensure_vehicle_editable()
        except ValueError as exc:
            self._show_error(str(exc))
            return
        if not self._waiting_files:
            self._csv_errors.clear()
        kinds, files = {}, [str(path) for path in files]
        bindings = {(path + FEATURE_RECIPE_SUFFIX).casefold() for path in files}
        files = [path for path in files if path.casefold() not in bindings]     # found beside their mesh
        for path in files:
            name = path.casefold()
            kinds.setdefault(
                "vehicle" if name.endswith(FEATURE_RECIPE_SUFFIX)
                else "mesh" if name.endswith(SURFACE_MESH_SUFFIXES) else Path(name).suffix, []).append(path)
        if "vehicle" in kinds:
            steps = [lambda: self._load_recipe_file(kinds["vehicle"][0])]
        else:
            meshes = kinds.get("mesh", ())
            pairs = self._with_their_points(kinds)
            steps = [lambda: self._use_mesh(meshes[0])] if len(meshes) == 1 else []
            steps += [lambda path=path: self._use_placements(path)
                      for path in kinds.get(".csv", ()) if path not in pairs]
            if ".geo" in kinds:
                steps.append(lambda: self._use_sections(kinds[".geo"]))
            # Only then is it known which parts there are.
            if kinds.get(".grim"):
                steps.append(lambda: self._use_responses(kinds[".grim"], part, alone=len(files) == 1))
            # The points of a line are checked against the surface, so that comes first.
            steps += [lambda path=path: self._use_placements(
                path, pairs[path], part if len(files) == 1 else None) for path in pairs]
            if len(meshes) > 1:
                steps.append(lambda: self._which_one("the body's surface mesh", meshes))
        self._waiting_files += steps
        self._use_waiting_files()

    def _use_waiting_files(self):
        """Take the files one after the other, as reading a CSV goes on in the background."""

        if self._using_files:                   # a question about the one before is still open
            return
        self._using_files = True
        try:
            while self._waiting_files and not self.job_is_running():
                try:
                    self._waiting_files.pop(0)()
                except Exception as exc:
                    self._show_error(str(exc))
        finally:
            self._using_files = False

    def _which_one(self, what, paths, *others):
        raise ValueError(" ".join([*others, f"Which one is {what}: {_short_names(paths)}? Drop that file alone."]))

    def _use_mesh(self, path):
        self.show_part("body")
        self.surface_picker.set_path(path)
        self.surface_picker.editing_finished.emit()
        self._announce(f"{Path(path).name} is the body's surface mesh now.")

    def _with_their_points(self, kinds):
        """{CSV of points: 2-D responses that came with it}; these are taken out of the dropped responses."""

        pairs, responses = {}, kinds.get(".grim", [])
        paths = [path for path in kinds.get(".csv", ()) if self._is_path(path)]
        flats = [path for path in responses if "2-D" in response_traits(path)] if paths else []
        for path in paths:
            same = [each for each in flats if Path(each).stem.casefold() == Path(path).stem.casefold()]
            pairs[path] = same or (flats if len(paths) == 1 and len(flats) <= 2 else [])
            for each in pairs[path]:
                responses.remove(each)
        return pairs

    @staticmethod
    def _is_path(path):
        try:
            return placement_kind(path) == "line"
        except ValueError:
            return False                        # it is said when the file has its turn

    def _use_placements(self, path, responses=(), part=None):
        with self._keeping_csv_errors():
            kind = placement_kind(path)
            if not kind:
                raise ValueError(f"{Path(path).name} holds neither points nor lines. "
                                 "For a line expansion its columns are x, y, z, and line for several lines.")
        if kind == "point":
            self._import_points(path)
        elif part is not None and part[0] == "line" and part[1]:
            self.use_line_points(part[1], path)
        else:
            self._add_line(responses, path)

    @contextmanager
    def _keeping_csv_errors(self):
        """The responses that come with a CSV need to know that it could not be read."""

        try:
            yield
        except Exception as exc:
            self._csv_errors.append(str(exc))
            raise

    def _use_sections(self, paths):
        self.add_wing(paths)
        self._focus_wing_gap()

    def _use_responses(self, paths, part, *, alone):
        """Give each response to the part it is named after, and any other to the body.

        One that is dropped ``alone`` goes to the ``part`` it was dropped on, or to the one that is
        selected. A 3-D one that is a difference is a new part, such as an inlet. While there is no
        body another one is the body, unless it is a 2-D one. A 2-D one that no line waits for is
        taken as that of a new line. Without the CSV files that could not be read it is not known
        which parts there are.
        """

        listed = [each for each in self.vehicle_parts() if each.kind in ("point", "line")]
        parts = [each.key for each in listed if each.name]
        unanswered = [each.key for each in listed if not each.source]
        unread = self._csv_errors or [
            f"{Path(each.source).name} could not be read." for each in listed if not each.name]
        body, bodies, misfits, unclear, flats, added = ("body", ""), [], [], [], [], []
        pieces = [("piece", piece["name"]) for piece in self.model.values.pieces]
        for path in paths:
            name, summary = Path(path).name, response_summary(path)
            flat, solid = "Quantity: sigma_2d" in summary, "Quantity: sigma_3d" in summary
            traits = response_traits(path)
            difference = bool(traits & DIFFERENCES)
            solved = is_estimate(path) and not difference       # a whole body
            in_place = solved or "vehicle axes" in traits       # never the response of a point
            misfit = lambda key: solid if key[0] == "line" else flat or in_place and key[0] == "point"
            targets = [key for key in parts if key[1].casefold() == Path(path).stem.casefold()] or [
                ("piece", each["name"]) for each in self.model.values.pieces
                if Path(each["response"]).name.casefold() == name.casefold()]
            if alone and part in [*parts, *pieces, body]:
                targets = [part]
            elif (alone and not targets and self._selected_part in parts and not misfit(self._selected_part)
                    and (self._selected_part in unanswered if flat or difference else self.base_picker.path()
                         and not _same_file(path, self.base_picker.path()))):
                targets = [self._selected_part]
            target = (targets or [body])[0]
            if flat and target == body and not (alone and part == body) and not unread:
                flats.append(path)          # of a line that is not on the vehicle yet
                continue
            if misfit(target):
                misfits.append(
                    f"{name} is a 2-D response, to be expanded along a line. Use + Add part → Line expansion…, "
                    "or drop it on its line in the parts list." if flat
                    else f"{name} is a body from the PO solver, not the response of a point." if solved
                    and target[0] == "point" else f"{name} was solved in the vehicle's axes, so it is not the "
                    "response of a point. Use + Add part → Inlet or other 3-D part…." if target[0] == "point"
                    else f"{name} is a 3-D response, for the body or a point, not for a line.")
                continue
            if target == body:
                (unclear if unread and not (alone or solved or difference and in_place)
                 else added if difference and not (alone and part == body) else bodies).append(path)
                continue
            if target[0] == "piece":
                before = self._piece_record(target[1])["response"]
                self._piece_record(target[1])["response"] = path
                self.show_part(*target)
                self._wings_changed()
                self._announce(f"{name} is the response of {target[1]} now." if _same_file(before, path) or not before
                               else f"{name} is the response of {target[1]} now, in place of {Path(before).name} from "
                               f"{Path(before).parent}.")
                continue
            self._mapping_editor(target[0]).set_path(target[1], path)
            self.show_part(*target)
            self._announce(f"{name} is the response of {part_label(target[1])} now.")
        if unclear:
            misfits.append(" ".join(unread) + f" So it is not clear what {_short_names(unclear)} "
                           f"{'is' if len(unclear) == 1 else 'are'} for. Correct the CSV, then drop them together again.")
        around, bodies = (bodies, []) if is_ring_pair(bodies) else ([], bodies)
        if len(flats) > 2:
            misfits.append(f"{_short_names(flats)} are 2-D responses. Drop each together with the CSV of its points.")
        use = self._body_or_part(bodies[0], on_body=alone and part == body) if len(bodies) == 1 else ""
        if use == "part":
            added.append(bodies[0])
        elif use == "body":
            before = self.surface_picker.path()
            self.show_part(*body)
            self.base_picker.set_path(bodies[0])
            self.base_picker.editing_finished.emit()
            self._enter_solved_mesh(beside=True)        # it can be solved again, from another mesh
            mesh = self.surface_picker.path()
            self._announce(f"{Path(bodies[0]).name} is the body of this vehicle now" + (
                "." if _same_file(before, mesh) else f", with its mesh {Path(mesh).name}."))
        if len(bodies) > 1:
            self._which_one("the body", bodies, *misfits)
        for path in added:
            try:
                self.add_piece(path)
            except (OSError, ValueError) as exc:
                misfits.append(str(exc))
        if around:                      # the round body with a gap around it, and without it
            self.add_ring(*sort_pair(around))
        if 1 <= len(flats) <= 2:
            self._add_line(flats)
        if misfits:
            raise ValueError(" ".join(misfits))

    # ---- adding parts ------------------------------------------------------

    def _add_body(self):
        self.show_part("body")
        self.base_picker._browse()

    def _import_points(self, path=""):
        """Add the points of a placement CSV, or let it replace the current ones."""

        from PySide6.QtWidgets import QFileDialog, QMessageBox
        if self.job_is_running() or self._placement_editors:
            return
        picker = self.point_csv_picker
        path = path or QFileDialog.getOpenFileName(self, picker.caption, "", picker.file_filter)[0]
        if not path:
            return

        def use_instead():
            picker.set_path(path)
            self.show_part("point")
            picker.editing_finished.emit()

        use = use_instead
        if picker.path() and not _same_file(picker.path(), path):
            question = QMessageBox(self)
            question.setWindowTitle("Add points")
            question.setText(f"This vehicle already has points from {Path(picker.path()).name}.")
            question.setInformativeText(
                f"Add the points of {Path(path).name} to them, or use them instead? "
                "Both files must use the vehicle's units.")
            add = question.addButton("Add", QMessageBox.AcceptRole)
            replace = question.addButton("Use instead", QMessageBox.DestructiveRole)
            question.addButton(QMessageBox.Cancel)
            question.exec()
            if question.clickedButton() not in (add, replace):
                return
            if question.clickedButton() is add:
                use = lambda: self.add_point_csv(path)

        def read():
            with self._keeping_csv_errors():
                use()

        self._waiting_files.insert(0, read)     # a preview may have begun behind the question
        self._use_waiting_files()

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
        from .vehicle_builder import free_name
        unique = free_name(name, self.model.values.wings)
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

    # ---- parts solved in 3-D -------------------------------------------------

    def _add_piece(self):
        from PySide6.QtWidgets import QFileDialog
        from .gap_page import GRIM_FILTER
        if self.job_is_running() or self._placement_editors:
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Choose what the part adds: the response with it less the one without it", "", GRIM_FILTER)
        try:
            if is_ring_pair(paths):             # not subtracted yet: with the gap around the body, and without it
                self.add_ring(*sort_pair(paths))
                return
            for path in paths:
                self.add_piece(path)
        except Exception as exc:
            self._show_error(str(exc))

    def _piece_record(self, name):
        return next((piece for piece in self.model.values.pieces if piece["name"] == name), None)

    def _piece_edited(self, name, record):
        """Store the record handed back by the page of a 3-D part."""

        if record["name"].casefold() in {
                piece["name"].casefold() for piece in self.model.values.pieces if piece["name"] != name}:
            self._announce(f"Another part is already named {record['name']}.")
            record["name"] = name
        self.model.values.pieces = [
            record if piece["name"] == name else piece for piece in self.model.values.pieces]
        if self._selected_part == ("piece", name):
            self._selected_part = ("piece", record["name"])
        self._wings_changed()

    def _piece_problems(self):
        """(part key, what to do) for every 3-D part that is in use and incomplete."""

        problems = ((piece["name"], self.model.piece_problem(piece)) for piece in self.model.active_pieces())
        return [(("piece", name), problem) for name, problem in problems if problem]

    # ---- gaps all the way around -------------------------------------------

    def _ring_record(self, name):
        return next((ring for ring in self.model.values.rings if ring["name"] == name), None)

    def _ring_edited(self, name, record):
        """Store the record handed back by the page of a gap around the body."""

        if record["name"].casefold() in {
                ring["name"].casefold() for ring in self.model.values.rings if ring["name"] != name}:
            self._announce(f"Another gap is already named {record['name']}.")
            record["name"] = name
        self.model.values.rings = [
            record if ring["name"] == name else ring for ring in self.model.values.rings]
        if self._selected_part == ("ring", name):
            self._selected_part = ("ring", record["name"])
        self._wings_changed()

    def _ring_problems(self):
        """(part key, what to do) for every gap around the body that is in use and incomplete."""

        found = []
        for ring in self.model.active_rings():
            problem = ring_problem(ring, base_dir=self.model.values.base_dir)
            if problem:
                found.append((("ring", ring["name"]), problem))
        return found

    def _add_when_drawn(self, entries):
        """Add a line part; a drawing of the vehicle that began behind the window ends first."""

        from PySide6.QtCore import QCoreApplication, QEventLoop

        while self.job_is_running() and self._active_kind == "input_preview":
            QCoreApplication.processEvents(QEventLoop.ExcludeUserInputEvents, 50)
        return self.add_line(entries)

    def _add_line(self, files=(), csv=""):
        """Ask for a line part; ``files`` are the 2-D responses and ``csv`` the points to start with."""

        from .line_dialog import LineDialog

        try:
            if self._active_kind != "input_preview":        # adding waits for the drawing, the window need not
                self._ensure_vehicle_editable()
            self._pull_values()
            pair = sort_pair(files) if len(files) == 2 else (*files, "", "")[:2]
            dialog = LineDialog(self._picker_type, self._add_when_drawn, self.look_at_lines,
                                units=self.model.values.coordinate_units, csv=csv, files=pair, parent=self)
            for picker in dialog.pickers.values():
                picker.set_loaded_dataset_catalog(self._loaded_dataset_catalog)
            dialog.exec()
        except Exception as exc:
            self._show_error(str(exc))
