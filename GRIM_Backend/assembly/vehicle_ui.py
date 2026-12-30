"""The vehicle's parts list and the settings of the selected part.

The form/model stays the single authority for response mappings, membership and
validation. These controls show that state as one list of parts: the body,
what is added to it, and the points and lines that were placed from CSVs.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

from . import status_colors
from .folder_ui import PartFolderMixin
from .model import (
    FEATURE_RECIPE_SUFFIX, SURFACE_MESH_SUFFIXES,
    _path_key, _resolved_user_path, holds_samples, is_estimate, response_summary,
)
from .gaps import (
    as_sentence, frequencies_ghz, frequency_problem, is_ring_pair, made_from, response_traits, ring_problem,
    sort_pair, subtract_gap,
)
from .line_points import csv_kind
from .pieces import placed_problem
from .values import IN_USE, LINE_RESPONSE_DEFAULTS, damaged_response, in_words, is_there

REVIEW = ("review", "")
DIFFERENCES = {"difference", "parts only"}      # traits of a response that holds only what is added


@dataclass(frozen=True)
class VehiclePart:
    # body, piece (a 3-D part where it was solved), point (copies of one), line, or ring (a gap around the body);
    # folder for the row of one in the list
    kind: str
    name: str           # name of a piece or ring, or dataset_id; "" for the body or an unread CSV; path of a folder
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
            (".grim", ".csv", FEATURE_RECIPE_SUFFIX, *SURFACE_MESH_SUFFIXES))]


def _same_file(one, other):
    """Whether two paths name one file. On Windows they can differ in slashes and capitals."""

    return one == other or bool(one and other) and _path_key(Path(one)) == _path_key(Path(other))


def _words(path):
    """The words in the name of a file, the same for one and for several."""

    return [re.sub(r"(?<=.)(e?s|e)$", "", word) for word in re.findall(r"[^\W\d_]+|\d+", Path(path).stem.casefold())]


def _is_named_after(csv, response):
    """Whether the name of a CSV holds that of a response, as latches.csv and latch_points.csv hold latch."""

    longer, own = _words(csv), _words(response)
    return bool(own) and any(longer[at:at + len(own)] == own for at in range(len(longer)))


def copy_dropped(event):
    """Accept dropped files, and leave them where they are.

    While Shift is held, Explorer proposes to move them, and removes its own if that is accepted.
    Qt keeps to the move where the source allows nothing else. Such files are refused.
    """

    from PySide6.QtCore import Qt
    event.setDropAction(Qt.DropAction.CopyAction)
    event.setAccepted(event.dropAction() != Qt.DropAction.MoveAction)


def _short_names(paths):
    return _short_list(Path(path).name for path in paths)


def _short_list(names, limit=3):
    names = list(names)
    extra = len(names) - limit
    return ", ".join(names[:limit]) + (f" and {extra} more" if extra > 0 else "")


class VehicleAssemblyUiMixin(PartFolderMixin):
    _last_mirror_axis = "x"         # chosen for a part in this window
    _shown_parts = _shown_rows = None       # what the parts list holds, and what it lists of that

    # ---- building ----------------------------------------------------------

    def _build_vehicle_header(self, outer):
        from PySide6.QtWidgets import QHBoxLayout, QLabel
        from GRIM_Backend.ui.no_wheel import NoWheelComboBox
        from .model import UNIT_CHOICES
        from .panel import _Title

        row = QHBoxLayout()
        self.vehicle_title = _Title("New vehicle", self)
        self.vehicle_title.setObjectName("featurePanelIntro")
        row.addWidget(self.vehicle_title, 1)
        units_label = QLabel("Units", self)
        self.coordinate_units = NoWheelComboBox(self)
        self.coordinate_units.addItem("Choose…", "")
        for label, value in UNIT_CHOICES:
            self.coordinate_units.addItem(label, value)
        self.coordinate_units.setCurrentIndex(self.coordinate_units.findData("inches"))
        self.coordinate_units.setToolTip("Units of the points in the CSVs. The points are in the axes of the mesh.")
        units_label.setBuddy(self.coordinate_units)
        row.addWidget(units_label)
        row.addWidget(self.coordinate_units)
        row.addWidget(self._build_file_button())
        outer.addLayout(row)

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
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QAbstractItemView, QHBoxLayout, QHeaderView, QMenu, QPushButton

        from .part_eyes import PartEyes
        from .parts_table import PartsTable

        table = self.parts_table = PartsTable(6, self)
        table.setObjectName("vehicleParts")
        table.setHorizontalHeaderLabels(["Use", "Part", "Placed", "Response", "", ""])
        self.part_eyes = PartEyes(table, 5)
        self.hidden_parts_changed = self.part_eyes.changed
        table.verticalHeader().hide()
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.ExtendedSelection)     # to put several in a folder
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.setStyleSheet(status_colors.PLAIN_AT_MOUSE)
        table.setShowGrid(False)
        table.setSizeAdjustPolicy(QAbstractItemView.AdjustToContents)
        table.setToolTip("Click a part to see its settings. Uncheck Use to leave it out.")
        header = table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for column, mode in enumerate((
            QHeaderView.ResizeToContents, QHeaderView.Stretch, QHeaderView.ResizeToContents,
            QHeaderView.Stretch, QHeaderView.ResizeToContents, QHeaderView.ResizeToContents,
        )):
            header.setSectionResizeMode(column, mode)
        table.itemChanged.connect(self._part_use_changed)
        table.itemSelectionChanged.connect(self._part_row_selected)
        table.cellDoubleClicked.connect(lambda *_: self._browse_selected_part())
        table.folder_clicked.connect(self._folder_row_clicked)
        table.folder_opened.connect(lambda row, on: self._close_folder(self._shown_rows[row][0].name, not on))
        table.dropped.connect(self._dropped_in_list)
        table.setContextMenuPolicy(Qt.CustomContextMenu)
        table.customContextMenuRequested.connect(self._show_list_menu)
        outer.addWidget(table)

        row = QHBoxLayout()
        self.add_part_button = QPushButton("+ Add part", self)
        menu = QMenu(self.add_part_button)
        self.add_part_actions = {
            "body": menu.addAction("Body…", self._add_body),
            "piece": menu.addAction("3-D part…", lambda: self._add_solid()),
            "line": menu.addAction("Line expansion (gap, seam, door)…", lambda: self._add_line()),
        }
        menu.addSeparator()
        self.add_part_actions["folder"] = menu.addAction("Folder", self._add_folder)
        self.add_part_button.setMenu(menu)
        row.addWidget(self.add_part_button)
        row.addStretch(1)
        self.review_button = QPushButton("Checks and options", self)
        self.review_button.setToolTip(
            "What can change the result, and which frequencies and angles are built.")
        self.review_button.setCheckable(True)
        self._before_review = ("body", "")
        self.review_button.clicked.connect(
            lambda: self.show_part(*(self._before_review if self._selected_part == REVIEW else REVIEW)))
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
        self.back_button = QPushButton("Back", card)
        self.back_button.setToolTip("Back to the part that was shown before.")
        self.back_button.clicked.connect(lambda: self.show_part(*self._before_review))
        row.addWidget(self.back_button)
        card_layout.addLayout(row)
        self.part_pages = QStackedWidget(card)
        self.part_pages.setMinimumHeight(150)  # a few rows; below that the parts area scrolls
        self._part_scrolls, layouts = {}, {}
        for kind in ("body", "piece", "ring", "point", "line", "folder", "review"):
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
        self._build_folder_page(layouts["folder"])
        card_layout.addWidget(self.part_pages, 1)
        outer.addWidget(card, 1)
        return layouts

    def _build_feature_page(self, kind, layout, picker_type):
        """Settings of the copies of a 3-D part, or of a line expansion."""

        from PySide6.QtWidgets import (
            QCheckBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
        )
        from GRIM_Backend.ui.no_wheel import NoWheelComboBox

        from .part_dialogs import (
            BARE_METAL_HINT, BARE_METAL_TEXT, COPIES_HINT, CSV_FILTER, FLIP_HINT, FLIP_TEXT,
        )
        from .line_table import LineTable
        from .mirror_choice import MirrorChoice
        from .stand_up_choice import StandUpChoice

        page = layout.parentWidget()
        host = QWidget(page)
        form = QFormLayout(host)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        points = picker_type(caption="Choose the CSV with the points", file_filter=CSV_FILTER, parent=host)
        points.setToolTip(COPIES_HINT if kind == "point" else "The points that the 2-D response is expanded along.")
        points.editing_finished.connect(lambda: self._part_points_chosen(kind))
        response = picker_type(
            caption="Choose the response of this part",
            file_filter="GRIM response (*.grim);;All files (*)", allow_loaded_dataset=True, parent=host)
        response.setToolTip("What this part adds: the solution with it less the one without it.")
        response.editing_finished.connect(lambda: self._part_response_chosen(kind))
        stand_up = bare_metal = model = None
        advanced = {}
        if kind == "line":
            form.addRow("Points CSV:", points)
            form.addRow("2-D response:", response)
            bare_metal = QCheckBox(BARE_METAL_TEXT, host)
            bare_metal.setToolTip(BARE_METAL_HINT)
            bare_metal.toggled.connect(lambda on: self._change_part_settings(kind, slant_correction=on))
            form.addRow("", bare_metal)
        else:
            form.addRow("3-D response:", response)
            stand_up = StandUpChoice(host)
            stand_up.changed.connect(lambda on: self._change_part_settings(kind, stand_up=on))
            form.addRow("", stand_up)
            form.addRow("Points CSV:", points)
        placement = QLabel(host)
        placement.setWordWrap(True)
        single = QPushButton("Choose which…", host)
        single.setToolTip("Leave out single placements of this part.")
        single.clicked.connect(self._choose_single_placements)
        row = QHBoxLayout()
        row.addWidget(placement, 1)
        row.addWidget(single)
        form.addRow("Placement:", row)
        notice, fix = QLabel(host), QPushButton(host)       # what to correct, and the way to do it
        notice.setWordWrap(True)
        fix.clicked.connect(lambda: self._fix_placements(kind))
        form.addRow(notice)                 # alone, as only then its row is as high as its text
        form.addRow("", fix)
        mirror = MirrorChoice("copy" if kind == "point" else "line", host)
        mirror.changed.connect(lambda axis: self._change_part_settings(kind, mirror=axis))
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
                "Outside the skin only: no return at looks from behind the skin that the part is on.")
            model.activated.connect(
                lambda _index: self._change_part_settings(kind, one_sided=bool(model.currentData())))
            form.addRow("Seen from:", model)
        info = QLabel(host)
        info.setWordWrap(True)
        info.setObjectName("featureHint")
        form.addRow(info)
        if kind == "line":
            advanced = self._build_line_advanced(form, host)
        layout.addWidget(host)
        unread = QLabel(f"The {kind}s of this vehicle can't be read. Remove them, and add them again from "
                        "their CSVs.", page)
        unread.setWordWrap(True)
        layout.addWidget(unread)
        layout.addStretch(1)
        if not hasattr(self, "vehicle_feature_controls"):
            self.vehicle_feature_controls = {}
        self.vehicle_feature_controls[kind] = {
            "form": host, "csv": points, "response": response, "placement": placement,
            "single": single, "notice": notice, "fix": fix, "mirror": mirror, "flip": flip, "lines": lines,
            "model": model, "info": info, "unread": unread, "stand_up": stand_up,
            "bare_metal": bare_metal, "advanced": advanced,
        }

    def _build_line_advanced(self, form, host):
        """How a 2-D response is turned into a 3-D one: the box of each setting."""

        from PySide6.QtWidgets import QFormLayout, QWidget

        from .panel import _DisclosureSection, _ExactBox

        section = self.line_advanced_section = _DisclosureSection("Advanced", host)
        content = QWidget(section)
        rows = QFormLayout(content)
        rows.setContentsMargins(0, 0, 0, 0)
        boxes = {}
        for key, label, lowest, highest, hint in (
                ("psi_tm_deg", "TM phase:", -36000.0, 36000.0, "0° for a file that is converted to 3-D already."),
                ("psi_te_deg", "TE phase:", -36000.0, 36000.0, ""),
                ("grazing_taper_deg", "Fade toward edge-on:", 0.0, 360.0,
                 "Weakens the line when seen less than this above the skin.")):
            box = boxes[key] = _ExactBox(lowest, highest, "°", content)
            box.setKeyboardTracking(False)      # a number that is still being typed changes nothing
            box.setToolTip(hint)
            box.valueChanged.connect(
                lambda value, key=key: self._change_part_settings("line", **{key: value}))
            rows.addRow(label, box)
        section.addWidget(content)
        section.header.clicked.connect(lambda opened: opened and self._reveal(box))
        form.addRow(section)
        return boxes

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
        self.find_files_button = QPushButton("Find files…", bar)
        self.find_files_button.setToolTip("Choose the folder they were moved to.")
        self.find_files_button.clicked.connect(self._find_files)
        self.find_files_button.hide()
        row.addWidget(self.find_files_button)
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
            "piece": [piece["name"] for piece in self.model.values.pieces],
            "ring": [ring["name"] for ring in self.model.values.rings],
            "point": self.model.point_dataset_ids, "line": self.model.line_dataset_ids,
        }.get(kind, ())
        return part_color(kind, list(names).index(name) if name in names else 0)

    def vehicle_parts(self):
        """Every part of the vehicle, in list order."""

        values, problems = self.model.values, getattr(self, "_part_problems", {})
        body = values.base_grim or values.surface_mesh
        parts = [VehiclePart(
            "body", "", "Body (estimate)" if is_estimate(values.base_grim, base_dir=values.base_dir)
            else "Body", "1" if body else "",
            Path(values.base_grim).name or "Choose file…",
            values.base_grim, None, problems.get(("body", ""), ""),
        )]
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
             values.excluded_point_placement_ids, values.point_locations_csv, self.point_mapping),
            ("line", self.model.line_dataset_ids, self.model.line_instances,
             values.excluded_line_ids, values.line_locations_csv, self.line_mapping),
        ):
            if source and not ids:
                parts.append(VehiclePart(
                    kind, "", "3-D parts" if kind == "point" else "Lines", "not read", Path(source).name,
                    source, None, problems.get((kind, ""), "")))
            members, mirrored = {}, set(self.model.mirrored_instance_ids(kind, enabled_only=False))
            for instance in instances:
                members.setdefault(instance[1], []).extend(
                    [instance[0] not in excluded] * (2 if instance[0] in mirrored else 1))
            files = mapping.mapping()
            for dataset_id in ids:
                on = members.get(dataset_id, ())
                word = f" {kind}" + ("" if len(on) == 1 else "s")
                parts.append(VehiclePart(
                    kind, dataset_id, part_label(dataset_id),
                    (f"{len(on)}{word}" if all(on) else f"{sum(on)} of {len(on)}{word}") if on else "",
                    Path(files.get(dataset_id, "")).name or "Choose file…", files.get(dataset_id, ""),
                    2 if all(on) else 1 if any(on) else 0, problems.get((kind, dataset_id), ""),
                ))
        return parts

    def apply_application_palette(self, palette):
        """Draw what has a color of its own for another theme, which status_colors follows by now."""

        self.part_eyes.follow(palette)
        self._shown_parts = None
        self._refresh_vehicle_ui()

    def _refresh_vehicle_ui(self):
        """Show the current parts, and the settings of the selected one."""

        if not hasattr(self, "part_pages") or not hasattr(self, "line_mapping"):
            return
        parts = self.vehicle_parts()
        keys = [part.key for part in parts] + [("folder", folder) for folder in self.model.values.folders.all()]
        if self._selected_part != REVIEW and self._selected_part not in keys:
            kind = self._selected_part[0]
            self._selected_part = next((key for key in keys if key[0] == kind != "folder"), keys[0])
        self._open_to_selected()
        rows = self._list_rows(parts)
        if (parts, rows) != (self._shown_parts, self._shown_rows):
            self._shown_parts, self._shown_rows = parts, rows
            self._draw_parts_table(rows)
        keys = [row[0].key for row in rows]
        marked = [key for key in self._marked if key in keys]
        self._marked = tuple(marked if self._selected_part in marked else {self._selected_part}.intersection(keys))
        self.parts_table.blockSignals(True)
        self.parts_table.mark([keys.index(key) for key in self._marked],
                              keys.index(self._selected_part) if self._marked else -1)
        self.parts_table.blockSignals(False)
        self._refresh_part_card()

    def _draw_parts_table(self, rows):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor
        from PySide6.QtWidgets import QTableWidgetItem

        table = self.parts_table
        table.blockSignals(True)
        try:
            table.setRowCount(len(rows))
            table.make_room(max(depth for _part, depth, _closed in rows))
            for row, (part, depth, closed) in enumerate(rows):
                folder = part.kind == "folder"
                use = QTableWidgetItem()
                use.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                if part.used is not None:
                    use.setFlags(use.flags() | Qt.ItemIsUserCheckable)
                    use.setCheckState((Qt.Unchecked, Qt.PartiallyChecked, Qt.Checked)[part.used])
                name = table.name_item(
                    part.label, self.palette().text().color() if folder else self.part_color(part.kind, part.name),
                    depth=depth, folder=folder, closed=closed, movable=part.kind != "body" and bool(part.name))
                response = QTableWidgetItem(part.response)
                response.setToolTip("" if folder else part.source or "Double-click to choose the file.")
                if part.response == "Choose file…":
                    response.setForeground(QColor(status_colors.todo()))
                left_out = part.used == 0
                status = QTableWidgetItem("" if left_out or part.placed == "empty" else "●" if part.problem else "✓")
                status.setForeground(QColor(status_colors.todo() if part.problem else status_colors.done()))
                status.setToolTip("Left out of this vehicle." if left_out else "\n".join(
                    map(as_sentence, part.problem.split("\n"))) if part.problem else "Nothing left to fill in.")
                status.setTextAlignment(Qt.AlignCenter)
                for column, item in enumerate((use, name, QTableWidgetItem(part.placed), response, status)):
                    table.setItem(row, column, item)
            self.part_eyes.fill([(part.label, self._parts_of(part.key)) for part, _depth, _closed in rows],
                                [part.key for part in self._shown_parts])
        finally:
            table.blockSignals(False)
        # Every part shows when there is room; a small window scrolls the list.
        def height(rows):
            return (table.horizontalHeader().sizeHint().height() + 2 * table.frameWidth() + 2
                    + sum(table.rowHeight(row) for row in range(min(rows, table.rowCount()))))
        table.setMinimumHeight(height(4))
        table.setMaximumHeight(height(8))

    def show_part(self, kind, name=""):
        """Select one part, or the checks and options, and show its settings."""

        if (kind, name) == REVIEW != self._selected_part:
            self._before_review = self._selected_part
        self._selected_part, self._marked = (kind, name), ()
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
        rows, row = self.parts_table.marked_rows(), self.parts_table.currentRow()
        if rows and max(rows) < len(self._shown_rows):
            self._marked = tuple(self._shown_rows[each][0].key for each in rows)
            self._selected_part = self._shown_rows[row if row in rows else rows[-1]][0].key
            self._refresh_part_card()
        elif not rows:                          # one row always stays selected
            self._refresh_vehicle_ui()

    # ---- the selected part -------------------------------------------------

    def _refresh_part_card(self):
        kind, name = self._selected_part
        part = next((row[0] for row in self._shown_rows if row[0].key == self._selected_part), None)
        self.part_pages.setCurrentWidget(self._part_scrolls[kind])
        self.part_title.setText("Checks and options" if part is None else part.label)
        self.part_selected.emit(kind, name if kind != "folder" else " › ".join(name))
        self.part_eyes.draw()                   # the selected row has colors of its own
        unlocked = not self.job_is_running()
        self.review_button.setChecked(part is None)
        self.back_button.setVisible(part is None)
        self.remove_part_button.setText("Remove folder" if kind == "folder" else "Remove")
        self.remove_part_button.setVisible(part is not None and bool(kind != "body" or part.placed))
        self.remove_part_button.setEnabled(unlocked)
        self.add_part_button.setEnabled(unlocked)
        if kind == "ring":
            ring = self._ring_record(name)
            if ring is not None:
                self.ring_page.set_ring(ring, base_dir=self.model.values.base_dir)
        elif kind == "piece":
            piece = self._piece_record(name)
            if piece is not None:
                self.piece_page.set_piece(piece, self.model.piece_problem(piece))
        elif kind == "folder":
            self._show_folder_page(name)
        elif kind in ("point", "line"):
            self._refresh_feature_page(kind, name, part, unlocked)

    def _refresh_feature_page(self, kind, name, part, unlocked):
        from .model import response_brief, response_summary
        from .part_dialogs import IN_PLACE_TEXT, NO_POINTS_TEXT, SAVED_POINTS_HINT, SAVED_POINTS_TEXT
        controls = self.vehicle_feature_controls[kind]
        controls["form"].setVisible(bool(name))
        controls["unread"].setVisible(not name)
        if not name:
            return
        mapping = self.point_mapping if kind == "point" else self.line_mapping
        if not controls["response"].edit.hasFocus() or controls["response"].path() != part.source:
            controls["response"].set_path(part.source)
        summary = response_summary(part.source, base_dir=self.model.values.base_dir) if part.source else ""
        controls["info"].setToolTip(summary)
        controls["info"].setText(
            response_brief(summary) if summary else
            "Choose what this part adds: the solution with it less the one without it. "
            + ("It needs VV, HH and cross-pol." if kind == "point" else "It needs TE and TM from a 2-D solve."))
        if kind == "line" and part.source and "whole" in response_traits(
                part.source, base_dir=self.model.values.base_dir):
            controls["info"].setText(
                "Check: this file is a whole 2-D solution, not a difference, so the line reads far too "
                "strong. Subtract the solution without the gap: + Add part → Line expansion… does it when "
                "you choose this file.")
        counted = part.placed
        settings = mapping.response_settings().get(name, {})
        instances = self.model.point_instances if kind == "point" else self.model.line_instances
        members = [instance[0] for instance in instances if instance[1] == name]
        images = len(set(members) & set(self.model.mirrored_instance_ids(kind)))
        if images:
            counted += f", {images} of them {'a mirror image' if images == 1 else 'mirror images'}"
        elif settings.get("mirror", False) and members:
            counted += ", the same on both sides already"
        controls["mirror"].show_axis(settings.get("mirror", False), self._mirror_axis_to_propose())
        controls["mirror"].setEnabled(unlocked)
        if controls["flip"] is not None:
            controls["flip"].blockSignals(True)
            controls["flip"].setChecked(settings.get("flip_drawing", False))
            controls["flip"].blockSignals(False)
            controls["flip"].setEnabled(unlocked)
        offsets = self.surface_offsets().get((kind, name))
        if kind == "line":
            self._list_lines(controls["lines"], name, settings, offsets)
        points = self.points_source(kind, name)
        if not controls["csv"].edit.hasFocus():
            controls["csv"].set_path(points)
            controls["csv"].edit.setToolTip(points or (SAVED_POINTS_HINT if members else ""))
        controls["csv"].setEnabled(unlocked)
        changed = (kind, name) in self.changed_sources()
        loose = offsets is not None and self._off_surface((kind, name))
        if offsets is not None and not loose:
            counted += ", on the surface"
        controls["placement"].setText(counted)
        controls["csv"].edit.setPlaceholderText(
            SAVED_POINTS_TEXT if members and not points else IN_PLACE_TEXT if kind == "point" else NO_POINTS_TEXT)
        controls["single"].setVisible(len(members) > 1)
        near = loose and abs(offsets.off).max() <= self._body_skin().near
        controls["notice"].setStyleSheet(f"color: {status_colors.todo()};")
        controls["notice"].setText(
            f"{Path(points).name} was changed after it was read." if changed else
            f"{as_sentence(loose)} The build accepts up to {self._surface_limit_words()}." if loose else "")
        controls["notice"].setVisible(bool(changed or loose))
        controls["fix"].setText("Read it again" if changed else "Move onto the surface")
        controls["fix"].setVisible(bool(changed or near))
        controls["fix"].setEnabled(unlocked)
        if kind == "point":
            controls["model"].setCurrentIndex(0 if settings.get("one_sided", True) else 1)
            lies = bool(part.source) and "on its side" in response_traits(
                part.source, base_dir=self.model.values.base_dir)
            standing = settings.get("stand_up", False)
            controls["stand_up"].show_state(standing, lies)
            controls["stand_up"].setVisible(lies or standing)
            controls["stand_up"].setEnabled(unlocked)
        else:
            shown = {**LINE_RESPONSE_DEFAULTS, **settings}
            for control in (controls["bare_metal"], *controls["advanced"].values()):
                control.blockSignals(True)
                control.setEnabled(unlocked)
            controls["bare_metal"].setChecked(shown["slant_correction"])
            for key, box in controls["advanced"].items():
                if box.value() != round(shown[key], box.decimals()):
                    box.setValue(shown[key])
            for control in (controls["bare_metal"], *controls["advanced"].values()):
                control.blockSignals(False)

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

    def _part_points_chosen(self, kind):
        """Another CSV for the selected part, or none for a 3-D part, which stays where it was solved then."""

        selected, name = self._selected_part
        if selected != kind or not name:
            return
        picker, before = self.vehicle_feature_controls[kind]["csv"], self.points_source(kind, name)
        path = picker.path()
        try:
            if kind == "point" and before and not path:
                self.leave_in_place(name)
                return
            if path and not _same_file(path, before):
                self.use_points(kind, name, path)
        except Exception as exc:
            picker.set_path(before)
            self._show_error(exc)
        else:
            picker.set_path(self.points_source(kind, name))

    def _fix_placements(self, kind):
        """What the button beside the warning of a part does."""

        selected, name = self._selected_part
        if selected != kind or not name:
            return
        try:
            if (kind, name) in self.changed_sources():
                self.use_points(kind, name, self.points_source(kind, name))
            else:
                self.move_onto_surface(kind, name)
        except Exception as exc:
            self._show_error(exc)

    # ---- on the surface or not ---------------------------------------------

    def event(self, event):
        """When the window or this tab is used again, files may have been changed elsewhere, or be there again."""

        from PySide6.QtCore import QEvent, QTimer
        if event.type() in (QEvent.WindowActivate, QEvent.Show) and hasattr(self, "build_button"):
            if self.changed_sources() != self._changed_sources:
                QTimer.singleShot(0, self._update_workflow_readiness)
            if self.files_changed():
                QTimer.singleShot(0, self._read_files_again)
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
        self._changed_sources = self.changed_sources()
        for kind, name in self._changed_sources:
            found[kind, name] = (f"read {Path(self.points_source(kind, name)).name} again for {part_label(name)}, "
                                 "it was changed")
        return list(found.items())

    def _narrow_responses(self):
        """(part key, what to do) for the parts in use whose response is another kind of file, lacks a frequency
        of the body, or can't be used as **Stand it up** is set."""

        values = self.model.values
        wanted = values.study_frequencies_ghz or frequencies_ghz(values.base_grim, base_dir=values.base_dir)
        return [((kind, name), problem)
                for kind, names, files in (
                    ("point", self.model.active_point_dataset_ids(), values.point_datasets),
                    ("line", self.model.active_line_dataset_ids(), values.line_datasets))
                for name in names
                if (problem := self._ending_problem(files.get(name, ""))
                    or frequency_problem(files.get(name, ""), wanted, base_dir=values.base_dir)
                    or kind == "point" and self._lying_problem(name))]

    def _ending_problem(self, file):
        there = file and is_there(_resolved_user_path(file, base_dir=self.model.values.base_dir))
        return f"choose a response that ends in .grim; {Path(file).name} does not" if (
            there and not file.lower().endswith(".grim")) else ""

    def _lying_problem(self, name):
        values = self.model.values
        response, stand_up = values.point_datasets.get(name, ""), values.point_response_settings.get(
            name, {}).get("stand_up", False)
        traits = response_traits(response, base_dir=values.base_dir)
        return placed_problem(response, base_dir=values.base_dir, stand_up=stand_up) if traits and (
            stand_up or "on its side" in traits) else ""

    def loose_places(self):
        """Where the points and lines that the view shows are too far off the surface, in meters."""

        return self._loose_places(self.surface_offsets().keys() - self.part_eyes.hidden())

    def _loose_places(self, keys):
        limit = self._surface_limit_m()
        return [offsets.places[number] for key, offsets in self.surface_offsets().items() if key in keys
                for number in offsets.beyond(limit)]

    def placements_on_surface(self):
        """Whether all points and lines are on the surface, also the hidden ones; None if not known."""

        return not self._loose_places(self.surface_offsets()) if self.surface_offsets() else None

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
        self._last_mirror_axis = changes.get("mirror") or self._last_mirror_axis
        mapping = self._mapping_editor(kind)
        mapping.set_response_settings(name, {**mapping.response_settings().get(name, {}), **changes})
        if changes.keys() & {"mirror", "flip_drawing"}:
            self._mark_preview_stale()
            self._schedule_geometry_preview()

    def _mirror_axis_to_propose(self):
        """That of the parts that are mirrored already, as all are on one body, or the last one chosen."""

        used = [axis for kind in ("point", "line") for axis in self.model.mirror_axes(kind).values()]
        return used[-1] if used else self._last_mirror_axis

    def _browse_selected_part(self):
        kind, name = self._selected_part
        if kind == "folder":
            self._close_folder(name, name not in self._closed_folders)
        elif self.job_is_running():
            return
        elif kind == "body":
            self.base_picker._browse()
        elif kind == "ring":
            self.ring_page.pickers["with_gap"]._browse()
        elif kind == "piece":
            self.piece_page.picker._browse()
        elif name:
            self.vehicle_feature_controls[kind]["response"]._browse()

    def _choose_single_placements(self):
        _kind, name = self._selected_part
        self.show_part(*REVIEW)
        self.spatial_feature_filter.setText(part_label(name))
        self._scroll_to(self.spatial_feature_tree)

    def _part_use_changed(self, item):
        from PySide6.QtCore import Qt
        if item.column() != 0:
            return
        keys = self._parts_of(self._shown_rows[item.row()][0].key)
        included = item.checkState() != Qt.Unchecked
        self._shown_rows = None
        if self.job_is_running():
            # Reset the view so an ignored click cannot misrepresent membership.
            self._refresh_vehicle_ui()
            return
        for records, kind in ((self.model.values.rings, "ring"), (self.model.values.pieces, "piece")):
            for record in records:
                if (kind, record["name"]) in keys:
                    record["enabled"] = included
        for kind, instances in (("point", self.model.point_instances), ("line", self.model.line_instances)):
            for instance_id, name, *_rest in instances:
                if (kind, name) in keys:
                    self.model.set_feature_instance_enabled(kind, instance_id, included)
        self._refresh_spatial_feature_tree()
        self._mark_preview_stale()
        self._schedule_geometry_preview()

    def _remove_selected_part(self):
        kind, name = self._selected_part
        if kind == "folder":
            self._remove_folder(name)
            return
        try:
            self._ensure_vehicle_editable()
            if kind == "body":
                self.base_picker.set_path("")
                self.surface_picker.set_path("")
                self._surface_path_changed()
                self._base_path_changed()
            elif kind == "ring":
                self.model.values.rings = [r for r in self.model.values.rings if r["name"] != name]
                self.model.values.folders.put([(kind, name)])
                self._parts_changed()
            elif kind == "piece":
                self.model.values.pieces = [p for p in self.model.values.pieces if p["name"] != name]
                self.model.values.folders.put([(kind, name)])
                self._parts_changed()
            elif name:
                self.remove_vehicle_feature(kind, name)
            else:
                self._clear_placement_csv(kind)
        except Exception as exc:
            self._show_error(exc)

    # ---- the body from the PO solver ---------------------------------------

    def use_solved_body(self, solved):
        """Take a response that the PO solver wrote, and its mesh, as the vehicle's body.

        ``solved`` holds the paths ``response`` and ``mesh``, the ``units`` of the mesh and
        ``flip_normals``. The mesh is empty when it was not found; that of another body goes then.
        """

        try:
            self._ensure_vehicle_editable()
        except ValueError as exc:
            self._show_error(exc)
            return False
        before, name = self.base_picker.path(), Path(solved["response"]).name
        if not self._may_replace_body(solved["response"]):
            return False
        same = _same_file(before, solved["response"])
        if not (solved["mesh"] or same) and self.surface_picker.path():
            self.surface_picker.set_path("")
            self._surface_path_changed()
        if solved["mesh"]:
            self.surface_units.setCurrentIndex(self.surface_units.findData(solved["units"]))
            self.flip_normals.setChecked(bool(solved["flip_normals"]))
            if self.surface_picker.path() != solved["mesh"]:
                same = same and _same_file(self.surface_picker.path(), solved["mesh"])
                self.surface_picker.set_path(solved["mesh"])
                self._surface_path_changed()
        if not same:                    # the file records its axes
            self.body_turn.clear()
        for key, control in self.study_fields.items():
            if not (same and holds_samples(solved["response"], key.split("_")[1], control.text())):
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
        if before == "" or _same_file(before, response):
            return True
        old, new = Path(before), Path(response)
        old, new = (f"{each.name} in {each.parent}" if old.name.casefold() == new.name.casefold() else each.name
                    for each in (old, new))
        return QMessageBox.question(
            self, "Replace the body?", f"The body of this vehicle is {old}. Use {new} instead? "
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
        """The part or folder whose row of the list is at this place on the screen."""

        table = self.parts_table
        place = table.viewport().mapFromGlobal(place)
        row = table.rowAt(place.y()) if table.viewport().rect().contains(place) else -1
        return self._shown_rows[row][0].key if 0 <= row < len(self._shown_rows) else None

    def use_files(self, files, part=None):
        """Take files as the surface mesh, the points of parts, the body or responses.

        A vehicle file is opened, and then the only one that is used. ``part`` is the one that a
        single file was dropped on, if any. New parts go in its folder, or in the folder that they
        were dropped on.
        """

        try:
            if self._active_kind in ("preview", "build"):
                self._ensure_vehicle_editable()
        except ValueError as exc:
            self._show_error(exc)
            return
        if part is not None and part[0] == "folder":
            self.show_part(*part)
            part = None
        self._folder_of_files = self._selected_folder() if part is None else self.model.values.folders.of(part)
        if not self._waiting_files:
            self._csv_errors.clear()
        kinds, files = {}, [str(path) for path in files]
        for path in files:
            name = path.casefold()
            kinds.setdefault(
                "vehicle" if name.endswith(FEATURE_RECIPE_SUFFIX)
                else "mesh" if name.endswith(SURFACE_MESH_SUFFIXES) else Path(name).suffix, []).append(path)
        if "vehicle" in kinds:
            vehicle, *others = kinds["vehicle"] + [path for path in files if path not in kinds["vehicle"]]
            steps = [lambda: self._load_recipe_file(vehicle)]
            if others:
                steps.append(lambda: self._tell_problem(
                    f"A vehicle is opened alone. Drop {_short_names(others)} again to use "
                    f"{'it' if len(others) == 1 else 'them'} too."))
        else:
            meshes = kinds.get("mesh", ())
            steps = [lambda: self._use_mesh(meshes[0])] if len(meshes) == 1 else []
            tables = {}
            for path in kinds.get(".csv", ()):
                try:
                    tables[path] = self._kind_of_csv(path)
                except (ValueError, OSError) as exc:
                    steps.append(lambda exc=exc: self._refuse_csv(exc))
            pairs = self._with_their_points(tables, kinds.get(".grim", []))
            if kinds.get(".grim"):
                steps.append(lambda: self._use_responses(kinds[".grim"], part, alone=len(files) == 1))
            # Points are checked against the surface, so that comes first.
            steps += [lambda path=path: self._use_points_csv(
                path, tables[path], pairs[path], part if len(files) == 1 else None) for path in tables]
            if len(meshes) > 1:
                steps.append(lambda: self._tell_problem(self._which_one("the body's surface mesh", meshes)))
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
                    self._tell_problem(exc)
        finally:
            self._using_files = False
        if not self._waiting_files:
            self._folder_of_files = None
        if self._drop_problems and not self._waiting_files:
            # What was left out has to be read, also when other files were taken after it.
            told, said = " ".join(dict.fromkeys(self._drop_problems)), self.status_label.text()
            self._drop_problems.clear()
            self._announce(told if said in told else said if told in said else f"{told} {said}")

    def _tell_problem(self, problem):
        """Show why something was not done. While dropped files are taken it is said at the end once more."""

        if self._using_files:
            self._drop_problems.append(in_words(problem))
        self._show_error(problem)

    @staticmethod
    def _which_one(what, paths):
        return f"Which one is {what}: {_short_names(paths)}? Drop that file alone."

    def _use_mesh(self, path):
        self.show_part("body")
        self.surface_picker.set_path(path)
        self.surface_picker.editing_finished.emit()
        self._announce(f"{Path(path).name} is the body's surface mesh now.")

    @staticmethod
    def _kind_of_csv(path):
        kind = csv_kind(path)
        if not kind:
            raise ValueError(f"{Path(path).name} holds no points. Its columns are x, y, z, with line for several "
                             "lines, or angle for a 3-D part.")
        return kind

    def _refuse_csv(self, exc):
        """The responses that come with a CSV need to know that it could not be read."""

        self._csv_errors.append(in_words(exc))
        raise exc

    def _with_their_points(self, tables, responses):
        """{CSV: responses that came with it}; these are taken out of the dropped ``responses``.

        ``tables`` tells what the points of each CSV are for. The files of a part on the vehicle
        belong together. Then the names decide: the same one, or a 3-D response that the CSV is
        named after, as latches.csv after latch.grim. Of what is left, a single CSV of its kind
        gets the responses of that kind. A response that may as well be the body is left out as
        long as there is no other body.
        """

        pairs = {path: [] for path in tables}
        traits = {path: response_traits(path) for path in responses} if tables else {}
        flats = [path for path in traits if "2-D" in traits[path]]
        solids = [path for path in traits if "3-D" in traits[path] and not (
            is_estimate(path) and not traits[path] & DIFFERENCES)]
        marked = [path for path in solids if traits[path] & {*DIFFERENCES, "own axes"}]
        has_body = bool(self.base_picker.path())
        stem = lambda path: Path(path).stem.casefold()

        def pair(csv, found):
            pairs[csv] = found
            for each in found:
                for held in (responses, flats, solids, marked):
                    if each in held:
                        held.remove(each)

        def fitting(kind):
            return (*(flats if kind != "copies" else ()),
                    *((solids if has_body or len(traits) > len(flats) + 1 else marked) if kind != "line" else ()))

        dropped = tuple(responses)
        for csv in tables:                      # parts can share a CSV or a response
            pair(csv, list(dict.fromkeys(each for _key, files in self._parts_with_files(csv, dropped) for each in files)))
        for csv, kind in tables.items():
            if not pairs[csv]:
                pair(csv, [each for each in fitting(kind) if stem(each) == stem(csv)][:1])
        for csv, kind in tables.items():
            named = [each for each in fitting(kind) if not pairs[csv] and _is_named_after(csv, each)]
            if len(named) == 1 and named[0] in solids:
                pair(csv, named)
        for kind in ("line", "copies", "either"):
            left = [csv for csv in tables if tables[csv] == kind and not pairs[csv]]
            if len(left) != 1:
                continue
            if kind != "copies" and 1 <= len(flats) <= 2:
                pair(left[0], list(flats))
            elif kind != "line":
                pair(left[0], list(marked or (solids if has_body else ())))
        return pairs

    def _parts_with_points(self, csv):
        """The parts that have their points from a CSV."""

        return [part for part in self.vehicle_parts() if part.kind in ("line", "point") and part.name
                and _same_file(self.points_source(*part.key), csv)]

    def _parts_with_files(self, csv, responses):
        """[(key, its responses)] of the parts with the points of a CSV whose response is one of ``responses``.

        That of a line may be the difference of two of them.
        """

        found = []
        for part in self._parts_with_points(csv) if responses else ():
            used = str(_resolved_user_path(part.source, base_dir=self.model.values.base_dir)) if part.source else ""
            files = [each for each in responses if _same_file(used, each)][:1]
            if used and not files and part.kind == "line":
                files = made_from(used, responses)
            if files:
                found.append((part.key, files))
        return found

    def _use_points_csv(self, path, kind, responses=(), part=None):
        """Take the points of a CSV for the ``part`` it was dropped on, or for a new part.

        One that parts have their points from already is read again for all of them, or for those whose
        response came with it.
        """

        if part is not None and part[1] and part[0] == "piece":
            self.place_piece(part[1], path)
            return
        if part is not None and part[1] and part[0] in ("line", "point"):
            known = [(part, ())]
        else:
            known = self._parts_with_files(path, responses) if responses else [
                (each.key, ()) for each in self._parts_with_points(path)]
        for key, files in known:
            difference = subtract_gap(*files) if len(files) == 2 else ""    # solved again, they have another one
            self.use_points(*key, path)
            if difference:
                self._mapping_editor(key[0]).set_path(key[1], difference)
        if known:
            return
        if kind == "either":
            traits = response_traits(responses[0] if responses else str(Path(path).with_suffix(".grim")))
            kind = "copies" if "3-D" in traits else "line" if "2-D" in traits else self._line_or_copies(path)
        if kind == "copies" and len(responses) > 1:
            raise ValueError(f"Which one is at the points of {Path(path).name}: {_short_names(responses)}? "
                             "Drop that file and the CSV together, without the others.")
        if kind:
            (self._add_solid if kind == "copies" else self._add_line)(responses, path)

    def _line_or_copies(self, path):
        """Asked where a CSV alone does not tell what its points are for; "" to leave it."""

        from PySide6.QtWidgets import QMessageBox

        question = QMessageBox(self)
        question.setWindowTitle("Line or copies?")
        question.setText(f"What are the points of {Path(path).name}?")
        question.setInformativeText("The points of a line expansion are joined. A 3-D part has a copy at each point.")
        line = question.addButton("Line expansion", QMessageBox.AcceptRole)
        copies = question.addButton("3-D part", QMessageBox.AcceptRole)
        question.addButton(QMessageBox.Cancel)
        question.exec()
        return {line: "line", copies: "copies"}.get(question.clickedButton(), "")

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
            if IN_USE in summary or summary == damaged_response(path):
                misfits.append(summary)
                continue
            flat, solid = "Quantity: sigma_2d" in summary, "Quantity: sigma_3d" in summary
            traits = response_traits(path)
            difference = bool(traits & DIFFERENCES)
            solved = is_estimate(path) and not difference       # a whole body
            misfit = lambda key: solid if key[0] == "line" else flat or solved and key[0] == "point"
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
                    else f"{name} is a whole body from the PO solver, not what a part adds." if target[0] == "point"
                    else f"{name} is a 3-D response, for the body or a 3-D part, not for a line.")
                continue
            if target == body:
                (unclear if unread and not (alone or solved or difference and "vehicle axes" in traits)
                 else added if (difference or "own axes" in traits) and not (alone and part == body)
                 else bodies).append(path)
                continue
            if target[0] == "piece":
                before = self._piece_record(target[1])["response"]
                self._piece_record(target[1])["response"] = path
                self.show_part(*target)
                self._parts_changed()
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
            misfits.append(self._which_one("the body", bodies))
        for path in added:
            try:
                if "own axes" in response_traits(path):         # it can't do without points
                    self._add_solid([path])
                else:
                    self.add_piece(path)
            except (OSError, ValueError) as exc:
                misfits.append(in_words(exc))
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

    def _parts_changed(self):
        self._mark_preview_stale()
        self._schedule_geometry_preview()

    # ---- 3-D parts that stay where they were solved --------------------------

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
        self.model.values.folders.rename_part(("piece", name), ("piece", record["name"]))
        if self._selected_part == ("piece", name):
            self._selected_part = ("piece", record["name"])
        self._parts_changed()

    def _piece_points_chosen(self, name, path):
        """A CSV for a 3-D part: from now on there is a copy at each of its points."""

        try:
            self.place_piece(name, path)
        except Exception as exc:
            self._refresh_vehicle_ui()
            self._show_error(exc)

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
        self.model.values.folders.rename_part(("ring", name), ("ring", record["name"]))
        if self._selected_part == ("ring", name):
            self._selected_part = ("ring", record["name"])
        self._parts_changed()

    def _ring_problems(self):
        """(part key, what to do) for every gap around the body that is in use and incomplete."""

        found = []
        for ring in self.model.active_rings():
            problem = ring_problem(ring, base_dir=self.model.values.base_dir)
            if problem:
                found.append((("ring", ring["name"]), problem))
        return found

    def _add_line(self, files=(), csv=""):
        """Ask for a line expansion; ``files`` are the 2-D responses and ``csv`` the points to start with."""

        from .part_dialogs import LineDialog
        self._ask_for_part(LineDialog, self.add_line, self.look_at_lines, files, csv)

    def _add_solid(self, files=(), csv=""):
        """Ask for a 3-D part; ``files`` are its response and ``csv`` the points to start with."""

        from .part_dialogs import SolidDialog
        self._ask_for_part(SolidDialog, self.add_part, self.look_at_points, files, csv)

    def _ask_for_part(self, dialog_type, add, look, files, csv):
        try:
            if self._active_kind != "input_preview":        # adding waits for the drawing, the window need not
                self._ensure_vehicle_editable()
            self._pull_values()
            pair = sort_pair(files) if len(files) == 2 else (*files, "", "")[:2]
            dialog = dialog_type(self._picker_type, lambda entries: self._add_when_drawn(add, entries), look,
                                 units=self.model.values.coordinate_units, csv=csv, files=pair,
                                 mirror_axis=self._mirror_axis_to_propose(), parent=self)
            for picker in dialog.pickers.values():
                picker.set_loaded_dataset_catalog(self._loaded_dataset_catalog)
            dialog.exec()
        except Exception as exc:
            self._tell_problem(exc)

    def _add_when_drawn(self, add, entries):
        """Add a part; a drawing of the vehicle that began behind the window ends first."""

        from PySide6.QtCore import QCoreApplication, QEventLoop

        while self.job_is_running() and self._active_kind == "input_preview":
            QCoreApplication.processEvents(QEventLoop.ExcludeUserInputEvents, 50)
        return add(entries)
