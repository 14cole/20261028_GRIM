import math
import copy
from html import escape
import threading
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from ghost_backend.geometry.materials import (
    segment_type_options,
    show_material_guide,
    choose_thin_layer,
)
from ghost_backend.ui.table_editors import ScrollSafeComboBox
from ghost_backend.ui.geometry_inspection import ChoiceMenu, GeometryInspectionMixin

try:
    from PySide6.QtCore import QEvent, Qt, Signal, QItemSelectionModel, QThread, QTimer
    from PySide6.QtWidgets import (
        QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout,
        QHeaderView, QLabel, QMenu, QMessageBox, QPushButton, QToolButton, QSizePolicy, QSplitter,
        QStyle, QStyleOptionComboBox, QTableWidget, QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
    )
except ImportError:
    from PySide2.QtCore import QEvent, Qt, Signal, QItemSelectionModel, QThread, QTimer  # type: ignore
    from PySide2.QtWidgets import (  # type: ignore
        QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout,
        QHeaderView, QLabel, QMenu, QMessageBox, QPushButton, QToolButton, QSizePolicy, QSplitter,
        QStyle, QStyleOptionComboBox, QTableWidget, QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
    )

try:
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
except ImportError:
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from matplotlib.collections import LineCollection

from ghost_backend.geometry.io import (
    IBC_KINDS,
    AtomicFileTransaction,
    Segment,
    build_geometry_snapshot,
    build_geometry_text,
    is_ibc_inline_row,
    is_tabulated_row,
    material_filename_from_row,
    parse_geometry,
)
from ghost_backend.runs.setup import FASTENER, HALF_OUTLINE, looks_like_fastener, looks_like_half_outline


SEGMENT_TYPE_OPTIONS: 'List[Tuple[str, str]]' = segment_type_options()
MESH_N_TOOLTIP = (
    "N in messages and in the .geo file.\n"
    "\u221220: 20 panels per wavelength\n"
    "20: 20 panels on each line of the segment\n"
    "0: automatic, the same as \u221220"
)





class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.ax = self.fig.add_subplot(111)
        self.fig.subplots_adjust(left=.16, right=.97, bottom=.16, top=.90)
        super().__init__(self.fig)
        self.setParent(parent)

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.updateGeometry()

    def draw(self):
        """The y axis gets more room where its numbers would push its label out of the picture."""
        for _ in range(3):      # other numbers can stand on the axis then
            self.ax.apply_aspect()
            label = self.ax.yaxis.get_tightbbox(self.get_renderer())
            left = .16 if label is None else max(.16, min(.5, (self.ax.bbox.x0 - label.x0 + 4) / self.fig.bbox.width))
            if abs(left - self.ax.get_position(original=True).x0) * self.fig.bbox.width < .5:
                break
            self.fig.subplots_adjust(left=left)
        super().draw()

    def inaxes(self, xy):
        # Matplotlib's default canvas hit test omits child axes. Route events
        # before picking/navigation callbacks so the inset owns its clicks.
        main = super().inaxes(xy)
        for child in sorted(self.ax.child_axes, key=lambda ax: ax.get_zorder(), reverse=True):
            if child.get_visible() and child.patch.contains_point(xy):
                return child
        return main


class GeometryNavigationToolbar(NavigationToolbar):
    toolitems = [item for item in NavigationToolbar.toolitems if item[0] not in ("Subplots", "Customize")]

    def __init__(self, canvas, parent):
        super().__init__(canvas, parent, coordinates=False)
        self.position = QLabel(parent)
        self.position.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.position.setMinimumWidth(self.position.fontMetrics().horizontalAdvance("(x, y) = (-88.88, -88.88)"))

    def set_message(self, text):
        self.position.setText(text)

    def press_pan(self, event):
        if event.inaxes in self.canvas.ax.child_axes:
            return
        super().press_pan(event)

    def press_zoom(self, event):
        if event.inaxes in self.canvas.ax.child_axes:
            return
        super().press_zoom(event)


class _GeometryValidationWorker(QThread):
    ready = Signal(int, object)
    failed = Signal(str)
    active = set()

    def __init__(self):
        super().__init__()
        self.abort = threading.Event()
        self.active.add(self)
        self.finished.connect(lambda: self.active.discard(self))

    def checkpoint(self):
        if self.abort.is_set():
            raise InterruptedError('Validation canceled.')

    def run(self):
        try:
            result = self.audit.run()
            self.checkpoint()
            self.ready.emit(self.version, result)
        except Exception as exc:
            self.failed.emit(str(exc))


class _GeometryValidationDialog(QDialog):
    locate_row = Signal(int)

    def __init__(self, parent, grouped):
        super().__init__(parent)
        self.setWindowTitle("Geometry Validation")
        self.setAttribute(Qt.WA_DeleteOnClose)
        errors, warnings = len(grouped["ERROR"]), len(grouped["WARN"])
        self.summary = (f"{errors} error{'s' if errors != 1 else ''} and "
                        f"{warnings} warning{'s' if warnings != 1 else ''}."
                        if errors or warnings else "No errors or warnings.")
        layout = QVBoxLayout(self)
        summary_label = QLabel(self.summary)
        summary_label.setStyleSheet("border: none; background: transparent; font-weight: 600;")
        layout.addWidget(summary_label)
        tabs = QTabWidget()
        layout.addWidget(tabs, 1)
        first = None
        for level, title in (("ERROR", "Errors"), ("WARN", "Warnings"), ("INFO", "Information")):
            findings = grouped[level]
            if level == "INFO" and not findings:
                continue
            page = QTextBrowser()
            page.setAccessibleName(title)
            page.setOpenLinks(False)
            page.anchorClicked.connect(self._follow_row_link)
            index = tabs.addTab(page, f"{title} ({len(findings)})")
            if findings:
                if first is None:
                    first = index
                page.ensurePolished()
                color = page.palette().color(page.foregroundRole()).name()
                page.document().setDefaultStyleSheet(f"a {{ color: {color}; }}")
                page.setHtml("".join(self._finding_html(row, message) for _, row, message in findings))
            else:
                page.setPlainText(f"No {title.lower()}.")
        if first is not None:
            tabs.setCurrentIndex(first)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        bounds = self.screen().availableGeometry()
        height = min(460, 210 + 24 * max(map(len, grouped.values())))
        self.resize(min(700, int(bounds.width() * .9)), min(height, int(bounds.height() * .85)))

    @staticmethod
    def _finding_html(row, message):
        prefix = ""
        if row >= 0:
            label = f"Row {row + 1}"
            prefix = f'<a href="#{row}" title="Locate this segment">{label}</a>'
            if message.startswith(label + " ") or message.startswith(label + ":"):
                message = message[len(label):]
            else:
                prefix += " &mdash; "
        return "<p>" + prefix + escape(message).replace("\n", "<br>") + "</p>"

    def _follow_row_link(self, url):
        self.accept()
        self.locate_row.emit(int(url.fragment()))


def _complex_text(value):
    text = f"{value.real:.3g}" + (f" {value.imag:+.3g}j" if value.imag else "")
    return text.replace("-", "\u2212").replace(" \u2212", " \u2212 ").replace(" +", " + ")


def _segments(rows):
    return "1 segment" if len(rows) == 1 else f"{len(rows)} segments"


class _SegmentComboBox(ScrollSafeComboBox):
    """Its list is as wide as its longest text, also in a narrow column."""

    def width_for(self, count):
        """The width at which the box shows each of its first texts whole."""
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        room = self.style().subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxEditField, self)
        return self._text_width(count) + 4 + self.width() - room.width()

    def _text_width(self, count):
        # The size hint of the list is the same for every text in Qt's own style.
        return max(self.fontMetrics().horizontalAdvance(self.itemText(i)) for i in range(count))

    def showPopup(self):
        view = self.view()
        width = max(view.sizeHintForColumn(0), self._text_width(self.count()) + 2 * view.fontMetrics().height())
        view.setMinimumWidth(width + view.verticalScrollBar().sizeHint().width())
        super().showPopup()


class _SegmentTable(QTableWidget):
    """Columns of equal width, except that the narrow ones are as wide as their titles.

    No column is narrower than its title, the names of the types, or "None" and "Air".
    """
    narrow = {2}

    def share_width(self) -> 'None':
        header = self.horizontalHeader()
        titles = {column: header.sectionSizeHint(column) for column in range(self.columnCount())
                  if not self.isColumnHidden(column)}
        for column in titles:
            box = self.cellWidget(0, column)
            if box is not None:
                titles[column] = max(titles[column], box.width_for(box.count() if column == 1 else 1) + 1)
        equal = {column: width for column, width in titles.items() if column not in self.narrow}
        room = self.viewport().width() - sum(titles[column] for column in titles if column in self.narrow)
        while equal and max(equal.values()) * len(equal) > room:
            room -= equal.pop(max(equal, key=equal.get))
        for column, width in titles.items():
            if column in equal:
                header.setSectionResizeMode(column, QHeaderView.Stretch)
            else:
                header.setSectionResizeMode(column, QHeaderView.Fixed)
                header.resizeSection(column, width)

    def resizeEvent(self, event) -> 'None':
        super().resizeEvent(event)
        self.share_width()

    def changeEvent(self, event) -> 'None':
        super().changeEvent(event)
        if event.type() in (QEvent.StyleChange, QEvent.FontChange):
            self.share_width()


class GeometryTab(GeometryInspectionMixin, QWidget):
    dirty_changed = Signal(bool)


    geometry_changed = Signal()
    file_changed = Signal()         # another file was loaded, or the geometry was saved

    def __init__(self, parent=None):
        super().__init__(parent)
        self._validation_version = 0
        self._validation_worker = None
        self.geometry_changed.connect(self._cancel_validation)
        splitter = QSplitter(Qt.Horizontal)

        plot_container = QWidget()
        plot_layout = QVBoxLayout(plot_container)
        self.canvas = MplCanvas(plot_container)

        self.toolbar = GeometryNavigationToolbar(self.canvas, plot_container)
        self.toolbar.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        top_row = QHBoxLayout()
        top_row.addWidget(self.toolbar)
        view_menu, measure_menu = QMenu(self), QMenu(self)
        for name, menu in (("View", view_menu), ("Measure", measure_menu)):
            menu.setToolTipsVisible(True)
            button = QToolButton()
            button.setText(name)
            button.setPopupMode(QToolButton.InstantPopup)
            button.setMenu(menu)
            top_row.addWidget(button)
        self.btn_fit_all = QPushButton("Fit")
        self.btn_fit_all.setToolTip("Show the whole geometry")
        top_row.addWidget(self.btn_fit_all)
        top_row.addStretch(1)
        plot_layout.addLayout(top_row)
        plot_layout.addWidget(self.canvas, 1)
        self.normals_menu = ChoiceMenu("Normals", [
            ("Off", None), ("Spaced", "auto"), ("Selected segments", "selected"), ("All", "all")], self)
        view_menu.addMenu(self.normals_menu)
        self.action_show_impedance = view_menu.addAction("Impedance")
        self.action_show_impedance.setToolTip("Color the segments by impedance. A taper runs from the green to the red dot.")
        self.action_fill_materials = view_menu.addAction("Fill materials")
        self.action_fill_materials.setToolTip("Red marks show where the sides of the boundaries disagree.")
        for action in (self.action_show_impedance, self.action_fill_materials):
            action.setCheckable(True)

        self.lbl_gap = QLabel()
        self.lbl_gap.setWordWrap(True)
        self.lbl_gap.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_gap.hide()
        plot_layout.addWidget(self.lbl_gap)
        self.lbl_status = QLabel("")
        self.lbl_status.setWordWrap(True)
        status_row = QHBoxLayout()
        status_row.addWidget(self.lbl_status, 1)
        status_row.addWidget(self.toolbar.position)
        plot_layout.addLayout(status_row)
        splitter.addWidget(plot_container)
        # The theme frames all labels, and they would look like buttons here.
        self.setStyleSheet(".QLabel { border: none; background: transparent; }")

        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)

        btn_row = QHBoxLayout()
        self.btn_load = QPushButton("Load")
        self.btn_save = QPushButton("Save")
        self.btn_validate = QPushButton("Validate")
        self.cmb_geometry_mode = ScrollSafeComboBox()
        self.cmb_geometry_mode.setAccessibleName("Geometry mode")
        self.cmb_geometry_mode.addItem("2D geometry", "2d")
        self.cmb_geometry_mode.addItem("BoR profile", "bor")
        self.cmb_geometry_mode.setToolTip("BoR turns the half outline at X \u2265 0 around X = 0. The Solver page follows.")
        self.cmb_geometry_units = ScrollSafeComboBox()
        self.cmb_geometry_units.setAccessibleName("Geometry units")
        self.cmb_geometry_units.addItems(["inches", "meters"])
        self.cmb_geometry_units.setToolTip("A .geo file does not store its units. The numbers stay as they are.")
        self.lbl_size = QLabel()
        self.lbl_size.setAccessibleName("Size of the geometry")
        self.btn_material_models = QPushButton("Types\u2026")
        self.btn_material_models.setToolTip("What each segment type stands for, and which side is which")
        self.btn_material_models.clicked.connect(lambda: show_material_guide(self))
        for widget in (self.btn_load, self.btn_save, self.cmb_geometry_mode, self.btn_validate,
                       self.cmb_geometry_units, self.lbl_size):
            btn_row.addWidget(widget)
        btn_row.addStretch(1)
        btn_row.addWidget(self.btn_material_models)
        right_layout.addLayout(btn_row)

        self.table = _SegmentTable()
        self.table.setWordWrap(False)
        self.table.setRowCount(0)
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Name", "Type", "Panels", "Surface", "Material", "Material \u2212"])
        for column, tip in ((1, "TYPE in messages and in the .geo file"), (2, MESH_N_TOOLTIP),
                            (3, "IBC flag in messages and in the .geo file"),
                            (4, "pos_mat in messages and in the .geo file: the side that the normals point to"),
                            (5, "neg_mat in messages and in the .geo file: the side behind the normals")):
            self.table.horizontalHeaderItem(column).setToolTip(tip)
        self.table.setColumnHidden(5, True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        right_layout.addWidget(self.table)

        self.validation_results = QTableWidget(0, 3)
        self.validation_results.setHorizontalHeaderLabels(["Level", "Row", "Finding (click to locate)"])
        self.validation_results.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.validation_results.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.validation_results.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.validation_results.setColumnWidth(0, 58)
        self.validation_results.setColumnWidth(1, 42)
        self.validation_results.setMaximumHeight(200)
        self.validation_results.setWordWrap(True)
        self.validation_results.hide()
        self.validation_results.cellClicked.connect(self._select_validation_finding)
        right_layout.addWidget(self.validation_results)

        mesh_actions = QHBoxLayout()
        self.btn_segment_tools = QToolButton()
        self.btn_segment_tools.setText('Segment tools')
        self.btn_segment_tools.setPopupMode(QToolButton.InstantPopup)
        segment_menu = QMenu(self.btn_segment_tools)
        segment_menu.setToolTipsVisible(True)
        self.action_find_refinement = segment_menu.addAction('Select corners / junctions')
        self.action_refine_selected = segment_menu.addAction('Refine selected 2\u00d7')
        self.action_refine_selected.setToolTip('Twice as many panels on these segments')
        self.action_reverse_selected = segment_menu.addAction('Reverse selected direction')
        self.action_reverse_selected.setToolTip(
            'Turns the normals around. Materials stay on their sides of the normals.')
        self.btn_segment_tools.setMenu(segment_menu)
        self.action_find_refinement.triggered.connect(self._select_refinement_candidates)
        self.action_refine_selected.triggered.connect(self._refine_selected_segments)
        self.action_reverse_selected.triggered.connect(self._reverse_selected_segments)
        self.btn_assign_material = QToolButton()
        self.btn_assign_material.setText('Assign material')
        self.btn_assign_material.setPopupMode(QToolButton.InstantPopup)
        self.btn_assign_material.setToolTip(
            'Select conductor segments and one surface-impedance row below to assign it to all selected segments.')
        assignment_menu = QMenu(self.btn_assign_material)
        assignment_menu.setToolTipsVisible(True)
        self.action_apply_conductor_ibc = assignment_menu.addAction('Assign selected surface impedance')
        self.action_apply_conductor_ibc.setToolTip(
            'TYPE 2 conductors in air only. For a FREDDY coating, draw the outer coating envelope. '
            'This assigns impedance without adding thickness or bulk layers.')
        self.action_apply_conductor_ibc.triggered.connect(self._apply_selected_conductor_ibc)
        self.btn_assign_material.setMenu(assignment_menu)
        mesh_actions.addWidget(self.btn_segment_tools)
        mesh_actions.addWidget(self.btn_assign_material)
        mesh_actions.addStretch(1)
        right_layout.addLayout(mesh_actions)

        bottom_row = QHBoxLayout()

        ibc_box = QVBoxLayout()
        self.lbl_ibc = QLabel("Surface materials")
        self.table_ibc = QTableWidget()
        self.table_ibc.setRowCount(0)
        self.table_ibc.setColumnCount(0)
        ibc_box.addWidget(self.lbl_ibc)
        ibc_box.addWidget(self.table_ibc)
        ibc_btn_row = QHBoxLayout()
        self.btn_add_surface_material = QToolButton()
        self.btn_add_surface_material.setText('Add surface material')
        self.btn_add_surface_material.setPopupMode(QToolButton.InstantPopup)
        surface_menu = QMenu(self.btn_add_surface_material)
        surface_menu.setToolTipsVisible(True)
        self.action_ibc_add = surface_menu.addAction('Constant impedance')
        self.action_ibc_add_csv = surface_menu.addAction('Impedance from CSV...')
        self.action_ibc_add_csv.setToolTip(
            'CSV columns identify frequency (Hz/kHz/MHz/GHz), resistance and reactance (ohms). '
            'Column order, case and spacing may vary. Example: '
            'frequency_hz,resistance_ohm,reactance_ohm.')
        self.action_thin_layer_add = surface_menu.addAction('Thin dielectric layer (2D)...')
        self.action_thin_layer_add.setToolTip(
            'Create a transmitting thin-layer material from an existing dielectric and thickness. '
            'Assign it to a TYPE 1 midsurface separately; this is not a conductor coating.')
        self.btn_add_surface_material.setMenu(surface_menu)
        self.btn_ibc_remove = QPushButton('Remove selected')
        ibc_btn_row.addWidget(self.btn_add_surface_material)
        ibc_btn_row.addWidget(self.btn_ibc_remove)
        ibc_btn_row.addStretch(1)
        ibc_box.addLayout(ibc_btn_row)

        diel_box = QVBoxLayout()
        self.lbl_diel = QLabel("Dielectrics")
        self.table_diel = QTableWidget()
        self.table_diel.setRowCount(0)
        self.table_diel.setColumnCount(0)
        diel_box.addWidget(self.lbl_diel)
        diel_box.addWidget(self.table_diel)
        diel_btn_row = QHBoxLayout()
        self.btn_diel_add = QPushButton("+")
        self.btn_diel_add_csv = QPushButton("+ CSV")
        self.btn_diel_add_csv.setToolTip("CSV columns identify frequency (Hz/kHz/MHz/GHz), relative epsilon and mu real/imaginary parts. Column order, case and spacing may vary. Example: frequency_hz,eps_real,eps_imag,mu_real,mu_imag.")
        self.btn_diel_remove = QPushButton("Remove selected")
        diel_btn_row.addWidget(self.btn_diel_add)
        diel_btn_row.addWidget(self.btn_diel_add_csv)
        diel_btn_row.addWidget(self.btn_diel_remove)
        diel_btn_row.addStretch(1)
        diel_box.addLayout(diel_btn_row)

        bottom_row.addLayout(ibc_box, stretch=1)
        bottom_row.addLayout(diel_box, stretch=1)
        right_layout.addLayout(bottom_row)

        splitter.addWidget(right_container)

        splitter.setSizes([700, 700])
        main_layout = QHBoxLayout(self)
        main_layout.addWidget(splitter)

        self.btn_load.clicked.connect(self.load_geo)
        self.btn_save.clicked.connect(self.save_geo)
        self.btn_validate.clicked.connect(self.validate_geometry)
        self.action_ibc_add.triggered.connect(self._ibc_add_row)
        self.action_ibc_add_csv.triggered.connect(self._ibc_add_csv_row)
        self.action_thin_layer_add.triggered.connect(self._thin_layer_add_row)
        self.btn_ibc_remove.clicked.connect(self._ibc_remove_row)
        self.btn_diel_add.clicked.connect(self._diel_add_row)
        self.btn_diel_add_csv.clicked.connect(self._diel_add_csv_row)
        self.btn_diel_remove.clicked.connect(self._diel_remove_row)
        self.normals_menu.changed.connect(self._on_normals_changed)
        self.action_show_impedance.toggled.connect(self._on_show_impedance_toggled)
        self.action_fill_materials.toggled.connect(self._on_fill_materials_toggled)

        self.title: 'str' = "Geometry"
        self.segments: 'List[Segment]' = []
        self._only_sheet_and_pec = False
        self.ibcs_entries: 'List[List[str]]' = []
        self.dielectric_entries: 'List[List[str]]' = []
        self.segment_lines: 'List' = []
        self.segment_base_colors: 'List[str]' = []
        self._populating: 'bool' = False
        self._syncing_selection: 'bool' = False
        self._selected_row: 'Optional[int]' = None
        self._last_ext: 'str' = ".geo"
        self.loaded_path: 'str' = ""
        self._loaded_stamp = None
        self._dirty: 'bool' = False
        self._plot_theme: 'Optional[Dict[str, str]]' = None
        self.issue_rows: 'Set[int]' = set()
        self.normal_artists: 'List[Any]' = []

        self.impedance_artists: 'List[Any]' = []

        # Fill Materials (region preview): recomputed only when the geometry signature changes,
        # and debounced so a burst of table edits costs one analysis.
        self.region_artists: 'List[Any]' = []
        self._region_key = None
        self._region_report = None
        self._fastener = False
        self._region_hover: 'List[Tuple[Any, str]]' = []
        self._region_timer = QTimer(self)
        self._region_timer.setSingleShot(True)
        self._region_timer.setInterval(150)
        self._region_timer.timeout.connect(self._render_regions)

        self.table.itemChanged.connect(self._on_main_table_item_changed)
        self.table.itemSelectionChanged.connect(self._on_table_selection_changed)
        self.table_ibc.itemChanged.connect(self._on_small_table_changed)
        self.table_diel.itemChanged.connect(self._on_small_table_changed)
        self.canvas.mpl_connect("pick_event", self._on_plot_pick)

        self.canvas.mpl_connect("button_press_event", self._on_plot_button_press)
        self.canvas.mpl_connect("scroll_event", self._on_plot_scroll)
        self.canvas.mpl_connect("motion_notify_event", self._on_region_hover)
        self._normal_view = None
        self._axis_artist = None
        self.canvas.mpl_connect("draw_event", self._on_preview_draw)
        self.cmb_geometry_mode.currentIndexChanged.connect(self._on_geometry_mode_changed)
        self.btn_fit_all.clicked.connect(lambda: self._fit_geometry(selected=False))

        self._init_inspection(view_menu, measure_menu)
        view_menu.addSeparator()
        self.action_fit_selected = view_menu.addAction("Fit selected segments")
        self.action_fit_selected.triggered.connect(lambda: self._fit_geometry(selected=True))

        self.table.itemSelectionChanged.connect(self._update_material_actions)
        self.table_ibc.itemSelectionChanged.connect(self._update_material_actions)
        self.table_diel.itemSelectionChanged.connect(self._update_material_actions)
        self.cmb_geometry_mode.currentIndexChanged.connect(self._update_material_actions)
        self.geometry_changed.connect(self._update_material_actions)
        self._update_material_actions()

    def _update_material_actions(self, *_):
        rows = sorted({index.row() for index in self.table.selectedIndexes()})
        materials = {index.row() for index in self.table_ibc.selectedIndexes()}
        self.action_fit_selected.setEnabled(bool(rows))
        self.action_refine_selected.setEnabled(bool(rows))
        self.action_reverse_selected.setEnabled(bool(rows))
        self.btn_ibc_remove.setEnabled(bool(materials))
        self.btn_diel_remove.setEnabled(bool(self.table_diel.selectedIndexes()))
        self.action_thin_layer_add.setEnabled(self.geometry_mode() == '2d')
        compatible = bool(rows) and len(materials) == 1
        try:
            compatible = compatible and all(
                int(self.segments[row].properties[0]) == 2
                and all(int(value or 0) == 0 for value in self.segments[row].properties[3:5])
                for row in rows)
            if compatible:
                definition = self._read_small_table(self.table_ibc)[next(iter(materials))]
                compatible = str(definition[1]).lower() != 'thin_dielectric'
        except (ValueError, IndexError, TypeError):
            compatible = False
        self.action_apply_conductor_ibc.setEnabled(compatible)
        self.btn_assign_material.setEnabled(compatible)

    def geometry_mode(self):
        return str(self.cmb_geometry_mode.currentData() or "2d")

    def set_geometry_mode(self, mode):
        index = self.cmb_geometry_mode.findData(str(mode).lower())
        if index < 0:
            raise ValueError("Geometry mode must be '2d' or 'bor'.")
        self.cmb_geometry_mode.setCurrentIndex(index)

    def set_fastener(self, fastener):
        """Whether the outline of a round body is a fastener's, which ends on the skin around it."""
        if fastener != self._fastener:
            self._fastener = fastener
            self._on_geometry_mode_changed()

    def _meters_per_unit(self):
        return 0.0254 if self.geometry_units() == "inches" else 1.0

    def _on_geometry_mode_changed(self, *_):
        self._cancel_validation()
        self._update_geometry_axes()
        self._schedule_regions()
        self._render_normals()
        self.lbl_status.setText("")
        self.canvas.draw_idle()

    def _update_geometry_axes(self):
        if self._axis_artist is not None:
            try:
                self._axis_artist.remove()
            except (ValueError, NotImplementedError):
                pass
        self._axis_artist = None
        ax = self.canvas.ax
        if self.geometry_mode() == "bor":
            ax.set_xlabel(f"Radius X ({self._geometry_unit_label()})")
            ax.set_ylabel(f"Axial Z = Y ({self._geometry_unit_label()})")
            self._axis_artist = ax.axvline(0, color="#888888", linestyle="--", linewidth=1, zorder=2)
        else:
            ax.set_xlabel(f"X ({self._geometry_unit_label()})")
            ax.set_ylabel(f"Y ({self._geometry_unit_label()})")

    def _fit_geometry(self, *, selected=False):
        rows = sorted({i.row() for i in self.table.selectedIndexes()}) if selected else range(len(self.segments))
        points = [(x, y) for row in rows for x, y in zip(self.segments[row].x, self.segments[row].y)
                  if math.isfinite(x) and math.isfinite(y)]
        if not points:
            return
        xs, ys = zip(*points)
        span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)
        pad = 0.08 * span
        self.canvas.ax.set_xlim(min(xs) - pad, max(xs) + pad)
        self.canvas.ax.set_ylim(min(ys) - pad, max(ys) + pad)
        self.canvas.draw_idle()

    def _preview_view_key(self):
        ax = self.canvas.ax
        return (*ax.get_xlim(), *ax.get_ylim(), *ax.bbox.bounds)

    def _on_preview_draw(self, _event):
        changed = False
        if self.normals_menu.value() is not None and self._normal_view != self._preview_view_key():
            self._render_normals()
            changed = True
        if hasattr(self, "detail_menu") and self._refresh_detail_if_needed():
            changed = True
        if changed:
            self.canvas.draw_idle()

    def _select_validation_finding(self, row, _column):
        item = self.validation_results.item(row, 0)
        if item is not None:
            self._locate_validation_row(item.data(Qt.UserRole))

    def _locate_validation_row(self, target):
        if 0 <= target < len(self.segments):
            if not self._inspection_row_matches(target):
                self.material_menu.choose(None)
            self.table.selectRow(target)
            self._apply_selection(target)
            self._fit_geometry(selected=True)

    def is_dirty(self) -> 'bool':
        return bool(self._dirty)

    def _set_dirty(self, dirty: 'bool') -> 'None':
        value = bool(dirty)
        if value:
            self.geometry_changed.emit()
        if value == self._dirty:
            return
        self._dirty = value
        self.dirty_changed.emit(value)

    def _confirm_unsaved_changes(
        self, *, action: 'str', parent: 'Optional[QWidget]' = None
    ) -> 'bool':
        if not self.is_dirty():
            return True
        buttons = getattr(QMessageBox, "StandardButton", QMessageBox)
        shown_name = Path(self.loaded_path).name if self.loaded_path else "Untitled geometry"
        answer = QMessageBox.warning(
            parent or self,
            "Unsaved GHOST Geometry",
            f"'{shown_name}' has unsaved geometry or material changes. "
            f"Save them before {action}?",
            buttons.Save | buttons.Discard | buttons.Cancel,
            buttons.Save,
        )
        if answer == buttons.Cancel:
            return False
        if answer == buttons.Save:
            return bool(self.save_geo())
        return True

    def request_close(self, parent: 'Optional[QWidget]' = None) -> 'bool':
        if self._gap_worker is not None and self._gap_worker.isRunning():
            self._clear_gap()
            self.lbl_status.setText('Canceling minimum gap search. Close again after it finishes.')
            return False
        if self._validation_worker is not None and self._validation_worker.isRunning():
            self._cancel_validation()
            self.lbl_status.setText('Canceling validation. Close again after it finishes.')
            return False
        return self._confirm_unsaved_changes(action="closing GHOST", parent=parent)

    def apply_plot_theme(
        self, *, background: 'str', text: 'str', grid: 'str'
    ) -> 'None':
        """Apply the embedding shell's colors without changing standalone defaults."""

        self._plot_theme = {
            "background": str(background),
            "text": str(text),
            "grid": str(grid),
        }
        self._apply_plot_theme_to_axes()
        self._detail_dirty = True
        self.canvas.draw_idle()

    def _apply_plot_theme_to_axes(self) -> 'None':
        if self._plot_theme is None:
            return
        background = self._plot_theme["background"]
        text = self._plot_theme["text"]
        grid = self._plot_theme["grid"]
        self.canvas.fig.patch.set_facecolor(background)
        ax = self.canvas.ax
        ax.set_facecolor(background)
        ax.title.set_color(text)
        ax.xaxis.label.set_color(text)
        ax.yaxis.label.set_color(text)
        ax.tick_params(axis="both", colors=text)
        for spine in ax.spines.values():
            spine.set_color(grid)
        ax.grid(True, color=grid, alpha=0.45)

    def _segment_plot_colors(self) -> 'List[str]':
        dark_text = self._plot_theme["text"] if self._plot_theme else "black"
        return ["orange", "green", "#60a5fa", "gray", dark_text, "red", "#c084fc", "cyan"]

    def load_geo(self):
        fname, _ = QFileDialog.getOpenFileName(
            self, "Open Geometry File", "", "Geometry Files (*.geo);;All Files (*)"
        )
        return bool(fname) and self.open_file(fname)

    @staticmethod
    def _stamp(path):
        """What tells whether the file was written again."""
        try:
            found = os.stat(path)
        except OSError:
            return None
        return found.st_mtime_ns, found.st_size

    def saved_file(self) -> 'str':
        """The file that holds the geometry as it is here, or nothing."""
        return "" if self.is_dirty() else self.loaded_path

    def follow_file(self) -> 'bool':
        """Load the file again if another program wrote it and nothing was edited here since."""
        stamp = self._stamp(self.loaded_path) if self.saved_file() else None
        return stamp in (None, self._loaded_stamp) or self.open_file(self.loaded_path)

    def open_file(self, fname) -> 'bool':
        if not self._confirm_unsaved_changes(action="loading another geometry"):
            return False
        stamp = self._stamp(fname)
        try:
            raw = Path(fname).read_bytes()
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:          # written by a Windows program
                text = raw.decode("cp1252")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to read file: {e}")
            return False
        try:
            title, segments, ibcs_entries, dielectric_entries = parse_geometry(text)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to parse geometry: {e}")
            return False

        self.title = title
        self.segments = segments
        self._update_sheet_classification()
        self.ibcs_entries = ibcs_entries
        self.dielectric_entries = dielectric_entries
        self.loaded_path = os.path.abspath(fname)
        self._loaded_stamp = stamp

        self._populating = True
        try:
            self.table.clearContents()
            self.table.setRowCount(len(self.segments))
            for row, seg in enumerate(self.segments):
                props = self._ensure_prop_len(seg.properties, 5)
                n_value = props[1] if len(props) >= 2 else ""
                name_item = QTableWidgetItem(seg.name)
                name_item.setToolTip(f"<pre>{escape(seg.name)}</pre>")
                self.table.setItem(row, 0, name_item)
                self.table.setItem(row, 2, QTableWidgetItem(n_value))
                self.table.item(row, 2).setToolTip(MESH_N_TOOLTIP)
        finally:
            self._populating = False

        self._inspection_before_load()
        ax = self.canvas.ax
        ax.clear()
        self.segment_lines = []
        self.segment_base_colors = []
        self.issue_rows.clear()
        self._clear_normals()

        plot_colors = self._segment_plot_colors()

        for row, seg in enumerate(self.segments):
            props = seg.properties
            itype = props[0] if len(props) >= 1 else ""
            try:
                color_index = (int(itype) - 1) % len(plot_colors)
                base_color = plot_colors[color_index]
            except (ValueError, TypeError):
                base_color = plot_colors[row % len(plot_colors)]

            plot_x, plot_y = self._segment_plot_xy(seg)
            (line2d,) = ax.plot(plot_x, plot_y, color=base_color, linewidth=1.5, zorder=1)
            line2d.set_picker(True)
            line2d.set_pickradius(5)
            self.segment_lines.append(line2d)
            self.segment_base_colors.append(base_color)
        ax.set_title(self.title)
        self._update_geometry_axes()
        ax.set_aspect("equal", adjustable="datalim")
        ax.grid(True, alpha=0.3)
        self._apply_plot_theme_to_axes()

        self._populate_small_table(self.table_ibc, self.ibcs_entries, title_prefix="IBCS/Resistances")
        self._populate_small_table(
            self.table_diel,
            self.dielectric_entries,
            title_prefix="Dielectrics",
        )
        self._refresh_segment_dropdowns()

        self._selected_row = None
        self._refresh_segment_styles()
        self._render_normals()
        self._render_impedance_overlay()
        self._schedule_regions()
        self._update_status_label(-1)
        self.canvas.draw()


        self.geometry_changed.emit()
        self._set_dirty(False)
        self.file_changed.emit()
        return True

    def _populate_small_table(self, table: 'QTableWidget', rows: 'List[List[str]]', title_prefix: 'str'):
        if title_prefix == "IBCS/Resistances":


            headers = ["Flag", "Model / CSV", "R / d", "X / material", "R_end", "X_end"]
            col_count = len(headers)
        elif title_prefix == "Dielectrics":
            col_count = 5
            headers = ["Flag", "CSV file / Ep_real", "Ep_imag", "Mu_real", "Mu_imag"]
        else:
            col_count = max((len(r) for r in rows), default=0)
            headers = [f"Col {i+1}" for i in range(col_count)]

        table.blockSignals(True)
        try:


            for r in range(table.rowCount()):
                for c in range(table.columnCount()):
                    if table.cellWidget(r, c) is not None:
                        table.removeCellWidget(r, c)
            table.clearContents()
            table.setRowCount(len(rows))
            table.setColumnCount(col_count)
            table.setHorizontalHeaderLabels(headers)
            widths = [44, 135, 88, 88, 70, 70] if title_prefix == "IBCS/Resistances" else [44, 130, 75, 75, 75]
            for col in range(col_count):
                table.setColumnWidth(col, widths[col] if col < len(widths) else 85)
                table.horizontalHeaderItem(col).setToolTip(headers[col])

            for r, tokens in enumerate(rows):
                for c, token in enumerate(tokens):
                    if c >= col_count:
                        break
                    table.setItem(r, c, QTableWidgetItem(token))


            if title_prefix == "IBCS/Resistances":
                self._update_thickness_header()
                for r, tokens in enumerate(rows):
                    if len(tokens) < 2 or is_tabulated_row(tokens):
                        continue
                    if str(tokens[1]).lower() == "thin_dielectric":
                        table.setColumnWidth(2, max(table.columnWidth(2), table.fontMetrics().horizontalAdvance(tokens[2]) + 16))
                        table.item(r, 2).setToolTip("Physical layer thickness in the selected geometry units")
                        table.item(r, 3).setToolTip("Flag in the Dielectrics table (epsilon and mu)")
                        continue
                    self._install_ibc_kind_combo(table, r, tokens[1])
        finally:
            table.blockSignals(False)

    def _update_thickness_header(self):
        header = self.table_ibc.horizontalHeaderItem(2)
        if header is not None:
            header.setText(f"R / d ({self._geometry_unit_label()})")
            header.setToolTip(f"Impedance rows show resistance in ohms. Thin dielectric rows show thickness in {self.geometry_units()}.")

    def _install_ibc_kind_combo(self, table: 'QTableWidget', row: 'int', current_kind: 'str') -> 'None':
        cb = ScrollSafeComboBox()
        for kind in IBC_KINDS:
            cb.addItem(kind, userData=kind)
        target = (current_kind or "").strip().lower()
        idx = next((i for i, k in enumerate(IBC_KINDS) if k == target), 0)
        cb.setCurrentIndex(idx)
        cb.currentIndexChanged.connect(self._on_small_table_changed)


        table.setItem(row, 1, None)
        table.setCellWidget(row, 1, cb)

    def _ensure_prop_len(self, props: 'List[str]', n: 'int') -> 'List[str]':
        if len(props) < n:
            props.extend([""] * (n - len(props)))
        return props

    def _ibc_dropdown_options(self) -> 'List[Tuple[str, str]]':
        """The flags of the surface materials and what they stand for."""
        options = [("0", "None")]
        for flag, info in sorted(self._ibcs_lookup().items()):
            kind, row = info["kind"], info["raw"]
            if kind == "tabulated":
                text = info["filename"]
            elif kind == "thin_dielectric" and len(row) == 4:
                text = f"{row[2]} {self._geometry_unit_label()}, material {row[3]}"
            elif info["z_start"] is None:
                text = "incomplete"
            elif kind == "constant":
                text = f"{_complex_text(info['z_start'])} \u03a9"
            else:
                text = f"{_complex_text(info['z_start'])} \u2026 {_complex_text(info['z_end'])} \u03a9"
            options.append((str(flag), f"{flag}: {text}"))
        return options

    def _diel_dropdown_options(self) -> 'List[Tuple[str, str]]':
        """The flags of the dielectrics and what they stand for."""
        options: 'List[Tuple[str, str]]' = [("0", "Air")]
        seen: 'Set[int]' = set()
        rows = self._read_small_table(self.table_diel)
        for row in rows:
            if not row:
                continue
            try:
                flag = int(row[0])
            except (ValueError, TypeError):
                continue
            if flag <= 0 or flag in seen:
                continue
            seen.add(flag)
            if is_tabulated_row(row):
                filename = material_filename_from_row(row)
                options.append((str(flag), f"{flag}: {filename}"))
                continue
            try:
                eps_real, eps_imag, mu_real, mu_imag = map(float, row[1:5])
                text = f"\u03b5 {_complex_text(complex(eps_real, eps_imag))}"
                if (mu_real, mu_imag) != (1, 0):
                    text += f", \u03bc {_complex_text(complex(mu_real, mu_imag))}"
            except ValueError:
                text = "incomplete"
            options.append((str(flag), f"{flag}: {text}"))
        options.sort(key=lambda x: int(x[0]))
        return options

    def _make_segment_combo(
        self,
        options: 'List[Tuple[str, str]]',
        current: 'str',
        row: 'int',
        prop_index: 'int',
    ) -> 'QComboBox':
        """Build a QComboBox for the segment table. Connects the change handler only after the initial index is set."""
        cb = _SegmentComboBox()
        found_index = -1
        cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(8)
        cb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        current_clean = (current or "").strip()
        for i, (value, lbl) in enumerate(options):
            cb.addItem(lbl, userData=value)
            if value == current_clean:
                found_index = i
        if found_index < 0 and current_clean:
            cb.addItem(f"{current_clean}: not defined", userData=current_clean)
            found_index = cb.count() - 1
        if found_index >= 0:
            cb.setCurrentIndex(found_index)
        cb.currentIndexChanged.connect(
            lambda _idx, r=row, p=prop_index, w=cb: self._on_segment_combo_changed(r, p, w)
        )
        return cb

    def _refresh_segment_dropdowns(self) -> 'None':
        """Rebuild all segment-table comboboxes against the current IBC/dielectric tables."""
        if not self.segments:
            return
        ibc_opts = self._ibc_dropdown_options()
        diel_opts = self._diel_dropdown_options()
        was_populating = self._populating
        self._populating = True
        try:
            for row, seg in enumerate(self.segments):
                props = self._ensure_prop_len(seg.properties, 5)
                type_val = (props[0] or "").strip()
                self.table.setCellWidget(row, 1, self._make_segment_combo(SEGMENT_TYPE_OPTIONS, type_val, row, 0))
                self.table.setCellWidget(row, 3, self._make_segment_combo(ibc_opts, (props[2] or "").strip(), row, 2))
                self.table.setCellWidget(row, 4, self._make_segment_combo(diel_opts, (props[3] or "").strip(), row, 3))
                self.table.setCellWidget(row, 5, self._make_segment_combo(diel_opts, (props[4] or "").strip(), row, 4))
                self._apply_neg_mat_editability(row, type_val)
        finally:
            self._populating = was_populating
        self._show_used_columns()
        if self._selected_row is not None:
            self._update_status_label(self._selected_row)

    def _on_segment_combo_changed(self, row: 'int', prop_index: 'int', combo: 'QComboBox') -> 'None':
        if self._populating:
            return
        if row < 0 or row >= len(self.segments):
            return
        new_value = combo.currentData()
        if new_value is None:
            new_value = combo.currentText()
        new_value = str(new_value)

        seg = self.segments[row]
        props = self._ensure_prop_len(seg.properties, 5)
        props[prop_index] = new_value
        if prop_index == 0:
            self._update_sheet_classification()
        self._set_dirty(True)

        if prop_index == 0:
            seg.seg_type = new_value or None
            plot_colors = self._segment_plot_colors()
            try:
                color_index = (int(new_value) - 1) % len(plot_colors)
                base_color = plot_colors[color_index]
            except (ValueError, TypeError):
                base_color = plot_colors[row % len(plot_colors)]
            if row < len(self.segment_base_colors):
                self.segment_base_colors[row] = base_color
            self._refresh_segment_styles()
            self._apply_neg_mat_editability(row, new_value)
        self._show_used_columns()

        if prop_index in (0, 2):
            self._render_impedance_overlay()
            self.canvas.draw_idle()
        if prop_index in (0, 3, 4):
            self._render_normals()
            self._schedule_regions()
            self.canvas.draw_idle()

        if row == self._selected_row:
            self._update_status_label(row)

    def _ibc_add_row(self) -> 'None':
        current = self._read_small_table(self.table_ibc) if self.table_ibc.rowCount() > 0 else []
        used: 'Set[int]' = set()
        for row in current:
            try:
                used.add(int(row[0]))
            except (ValueError, IndexError, TypeError):
                pass
        next_flag = 1
        while next_flag in used:
            next_flag += 1

        current.append([str(next_flag), "constant", "50", "0", "0", "0"])
        self.ibcs_entries = current
        self._populate_small_table(self.table_ibc, current, title_prefix="IBCS/Resistances")
        self._refresh_segment_dropdowns()
        self._set_dirty(True)

    def _thin_layer_add_row(self):
        if self.geometry_mode() != '2d':
            QMessageBox.information(self, 'Thin dielectric layer', 'Thin dielectric layers are supported in 2D only.')
            return
        options = [(flag, label) for flag, label in self._diel_dropdown_options() if flag != "0"]
        if not options:
            QMessageBox.information(self, "Thin layer material", "Add a dielectric material (epsilon and mu) first.")
            return
        row = choose_thin_layer(self, options, self._geometry_unit_label())
        if row is None:
            return
        current = self._read_small_table(self.table_ibc)
        used = {self._parse_int_token(item[0], 0) for item in current if item}
        flag = 1
        while flag in used:
            flag += 1
        current.append([str(flag)] + row)
        self.ibcs_entries = current
        self._populate_small_table(self.table_ibc, current, title_prefix="IBCS/Resistances")
        self._refresh_segment_dropdowns()
        self._set_dirty(True)

    def _choose_material_csv(self, title: 'str', *, kind: 'Optional[str]' = None) -> 'str':
        if not self.loaded_path:
            QMessageBox.warning(
                self,
                "Save Geometry First",
                "Save or load the geometry before adding a material CSV. "
                "Material files must be beside the .geo file.",
            )
            return ""
        base_dir = os.path.dirname(os.path.abspath(self.loaded_path))
        filename, _selected_filter = QFileDialog.getOpenFileName(
            self, title, base_dir, "CSV Files (*.csv)"
        )
        if not filename:
            return ""
        if os.path.dirname(os.path.abspath(filename)) != base_dir:
            QMessageBox.warning(
                self,
                "Material File Location",
                "Choose a CSV in the same directory as the geometry file:\n"
                f"{base_dir}",
            )
            return ""
        basename = os.path.basename(filename)
        try:
            validated_name = material_filename_from_row(["1", basename])
            if validated_name is None:
                raise ValueError(f"Unsupported material filename: {basename!r}")
        except ValueError as exc:
            QMessageBox.warning(
                self,
                "Unsupported Material Filename",
                f"This CSV cannot be referenced by a .geo file:\n{exc}",
            )
            return ""
        if kind is not None:
            try:
                from ghost_backend.twod.geometry import MaterialLibrary
                rows = [["1", validated_name]]
                MaterialLibrary.from_entries(
                    rows if kind == "ibc" else [],
                    rows if kind == "material" else [],
                    base_dir,
                )
            except (ValueError, OSError) as exc:
                QMessageBox.warning(self, "Invalid Material CSV", str(exc))
                return ""
        return validated_name

    def attach_material_artifact(
        self, artifact_kind: 'str', csv_path: 'str'
    ) -> 'bool':
        """Copy a typed FREDDY artifact beside the active ``.geo`` and add it.

        This is intentionally a material-table handoff, not a generic CSV
        import. The exact production solver reader validates the source before
        a file is copied or a geometry row is changed.
        """

        kind = str(artifact_kind).strip().lower()
        if kind not in {"ibc", "material"}:
            QMessageBox.warning(
                self,
                "Unsupported FREDDY Artifact",
                "GHOST accepts only nominal IBC or material artifacts from "
                "FREDDY. Analysis CSVs cannot be attached.",
            )
            return False

        geometry_path = Path(self.loaded_path).expanduser().resolve() \
            if self.loaded_path else None
        if (
            geometry_path is None
            or geometry_path.suffix.lower() != ".geo"
            or not geometry_path.is_file()
        ):
            QMessageBox.warning(
                self,
                "No Active Saved Geometry",
                "Load or save the current GHOST geometry as a .geo file before "
                "attaching a FREDDY artifact. The CSV must live beside that "
                "saved geometry.",
            )
            return False

        source = Path(csv_path).expanduser().resolve()
        if source.suffix.lower() != ".csv" or not source.is_file():
            QMessageBox.warning(
                self,
                "FREDDY Artifact Missing",
                f"The selected nominal artifact is not a readable CSV:\n{source}",
            )
            return False


        try:
            destination_name = material_filename_from_row(
                ["1", source.name]
            )
            if destination_name is None:
                raise ValueError(f"Unsupported material filename: {source.name!r}")
        except ValueError as exc:
            QMessageBox.critical(
                self,
                "Invalid FREDDY Artifact Filename",
                f"The nominal CSV cannot be referenced by a .geo file:\n{exc}",
            )
            return False


        try:
            from ghost_backend.twod.solver import MaterialLibrary

            if kind == "ibc":
                MaterialLibrary.from_entries(
                    [["1", source.name]], [], str(source.parent)
                )
            else:
                MaterialLibrary.from_entries(
                    [], [["1", source.name]], str(source.parent)
                )
        except Exception as exc:
            label = "IBC" if kind == "ibc" else "material"
            QMessageBox.critical(
                self,
                "Invalid FREDDY Artifact",
                f"The nominal {label} CSV is not compatible with GHOST:\n{exc}",
            )
            return False

        destination = geometry_path.parent / destination_name
        opposite_table = self.table_diel if kind == "ibc" else self.table_ibc
        opposite_kind = "dielectric material" if kind == "ibc" else "IBC"
        opposite_reference = next(
            (
                row
                for row in self._read_small_table(opposite_table)
                if len(row) == 2
                and str(row[1]).strip().casefold()
                == destination.name.casefold()
            ),
            None,
        )
        if opposite_reference is not None:
            QMessageBox.warning(
                self,
                "Geometry Sidecar Type Conflict",
                f"'{destination.name}' is already referenced by this geometry "
                f"as {opposite_kind} flag {opposite_reference[0]}. One CSV "
                "cannot use both material schemas. Export the FREDDY artifact "
                "under a different filename and try again.",
            )
            return False

        same_file = os.path.normcase(str(source)) == os.path.normcase(
            str(destination.resolve())
        )
        if destination.exists() and not same_file:
            buttons = getattr(QMessageBox, "StandardButton", QMessageBox)
            answer = QMessageBox.question(
                self,
                "Replace Existing Geometry Sidecar?",
                f"A file named '{destination.name}' already exists beside:\n"
                f"{geometry_path.name}\n\n"
                "Replace it with the selected nominal FREDDY artifact? "
                "This can affect any geometry that references the same file.",
                buttons.Yes | buttons.No,
                buttons.No,
            )
            if answer != buttons.Yes:
                return False

        if kind == "ibc":
            table = self.table_ibc
            previous_model = [list(row) for row in self.ibcs_entries]
            title_prefix = "IBCS/Resistances"
            friendly_kind = "IBC"
        else:
            table = self.table_diel
            previous_model = [list(row) for row in self.dielectric_entries]
            title_prefix = "Dielectrics"
            friendly_kind = "dielectric material"

        previous_rows = [list(row) for row in self._read_small_table(table)]
        current = [list(row) for row in previous_rows]

        existing_row = next(
            (
                index
                for index, row in enumerate(current)
                if len(row) == 2
                and str(row[1]).strip().casefold()
                == destination.name.casefold()
            ),
            None,
        )
        if existing_row is None:
            used = {
                self._parse_int_token(row[0], 0)
                for row in current
                if row
            }
            flag = 1
            while flag in used:
                flag += 1
            current.append([str(flag), destination.name])
            selected_row = len(current) - 1
        else:
            selected_row = existing_row
            flag = self._parse_int_token(current[existing_row][0], 0)


            current[existing_row][1] = destination.name

        transaction = AtomicFileTransaction()
        try:
            if not same_file:
                transaction.stage_copy(source, destination)
            transaction.publish()

            if kind == "ibc":
                self.ibcs_entries = current
            else:
                self.dielectric_entries = current
            self._populate_small_table(
                table, current, title_prefix=title_prefix
            )
            table.selectRow(selected_row)
            self._refresh_segment_dropdowns()
            if kind == "ibc":
                self._render_impedance_overlay()
                self.canvas.draw_idle()
        except Exception as exc:
            rollback_errors: 'List[str]' = []


            if kind == "ibc":
                self.ibcs_entries = previous_model
            else:
                self.dielectric_entries = previous_model
            try:
                self._populate_small_table(
                    table,
                    previous_rows,
                    title_prefix=title_prefix,
                )
            except Exception as rollback_exc:
                rollback_errors.append(f"table restore: {rollback_exc}")
            try:
                self._refresh_segment_dropdowns()
            except Exception as rollback_exc:
                rollback_errors.append(f"segment controls: {rollback_exc}")
            if kind == "ibc":
                try:
                    self._render_impedance_overlay()
                    self.canvas.draw_idle()
                except Exception as rollback_exc:
                    rollback_errors.append(f"preview restore: {rollback_exc}")
            try:
                transaction.abort()
            except Exception as rollback_exc:
                rollback_errors.append(f"file restore: {rollback_exc}")

            detail = f"Could not attach the nominal CSV:\n{exc}"
            if rollback_errors:
                detail += "\n\nRollback warning(s):\n" + "\n".join(
                    rollback_errors
                )
            else:
                detail += "\n\nThe previous file and geometry table were restored."
            QMessageBox.critical(
                self,
                "FREDDY Artifact Attachment Failed",
                detail,
            )
            return False

        transaction.commit()
        self._set_dirty(True)

        QMessageBox.information(
            self,
            "FREDDY Artifact Attached",
            f"Attached '{destination.name}' beside '{geometry_path.name}' as "
            f"{friendly_kind} flag {flag}.\n\n"
            + ("For a collapsed PEC-backed stack, select the TYPE 2 outer-envelope "
               "segments and use Assign material > Assign selected surface impedance. "
               "Do not also model the collapsed bulk layers.\n\n" if kind == "ibc" else "")
            + "Use Save in the Geometry tab to persist this new reference in "
            "the .geo file.",
        )
        return True

    def _apply_selected_conductor_ibc(self):
        rows = sorted({index.row() for index in self.table.selectedIndexes()})
        material_rows = sorted({index.row() for index in self.table_ibc.selectedIndexes()})
        try:
            if not rows or len(material_rows) != 1:
                raise ValueError("Select conductor segments above and exactly one surface-material row below.")
            definition = self._read_small_table(self.table_ibc)[material_rows[0]]
            flag = int(definition[0])
            from ghost_backend.twod.solver import MaterialLibrary
            base_dir = str(Path(self.loaded_path).parent) if self.loaded_path else os.getcwd()
            library = MaterialLibrary.from_entries([definition], [], base_dir)
            model = library.impedance_models[flag]
            frequency = float(model.freqs_ghz[0]) if hasattr(model, "freqs_ghz") else 1.
            library.get_impedance(flag, frequency)
            for row in rows:
                props = self._ensure_prop_len(self.segments[row].properties, 5)
                if int(props[0]) != 2 or any(int(props[i] or 0) != 0 for i in (3,4)):
                    raise ValueError("This action requires TYPE 2 conductor segments with air (0) region flags. Bulk interfaces and free sheets need their own material workflow.")
        except (ValueError, IndexError, KeyError, OSError) as exc:
            QMessageBox.warning(self, "Apply conductor IBC", str(exc))
            return False
        for row in rows:
            self.segments[row].properties[2] = str(flag)
        self._refresh_segment_dropdowns()
        self._render_impedance_overlay()
        self.canvas.draw_idle()
        self._set_dirty(True)
        self.lbl_status.setText(f"Surface material {flag} assigned to {_segments(rows)}.")
        return True

    def _ibc_add_csv_row(self) -> 'None':
        filename = self._choose_material_csv("Choose IBC Material CSV (Hz)", kind="ibc")
        if not filename:
            return
        current = self._read_small_table(self.table_ibc)
        used = {
            self._parse_int_token(row[0], 0) for row in current if row
        }
        next_flag = 1
        while next_flag in used:
            next_flag += 1
        current.append([str(next_flag), filename])
        self.ibcs_entries = current
        self._populate_small_table(
            self.table_ibc, current,
            title_prefix="IBCS/Resistances"
        )
        self._refresh_segment_dropdowns()
        self._set_dirty(True)

    def _ibc_remove_row(self) -> 'None':
        sel = sorted({i.row() for i in self.table_ibc.selectedIndexes()}, reverse=True)
        if not sel:
            return
        current = self._read_small_table(self.table_ibc)
        for r in sel:
            if 0 <= r < len(current):
                del current[r]
        self.ibcs_entries = current
        self._populate_small_table(self.table_ibc, current, title_prefix="IBCS/Resistances")
        self._refresh_segment_dropdowns()
        self._set_dirty(True)

    def _diel_add_row(self) -> 'None':
        current = self._read_small_table(self.table_diel) if self.table_diel.rowCount() > 0 else []
        used: 'Set[int]' = set()
        for row in current:
            try:
                used.add(int(row[0]))
            except (ValueError, IndexError, TypeError):
                pass
        next_flag = 1
        while next_flag in used:
            next_flag += 1

        current.append([str(next_flag), "1.0", "0.0", "1.0", "0.0"])
        self.dielectric_entries = current
        self._populate_small_table(self.table_diel, current, title_prefix="Dielectrics")
        self._refresh_segment_dropdowns()
        self._set_dirty(True)

    def _diel_add_csv_row(self) -> 'None':
        filename = self._choose_material_csv("Choose Dielectric Material CSV (Hz)", kind="material")
        if not filename:
            return
        current = self._read_small_table(self.table_diel)
        used = {
            self._parse_int_token(row[0], 0) for row in current if row
        }
        next_flag = 1
        while next_flag in used:
            next_flag += 1
        current.append([str(next_flag), filename])
        self.dielectric_entries = current
        self._populate_small_table(
            self.table_diel, current,
            title_prefix="Dielectrics"
        )
        self._refresh_segment_dropdowns()
        self._set_dirty(True)

    def _diel_remove_row(self) -> 'None':
        sel = sorted({i.row() for i in self.table_diel.selectedIndexes()}, reverse=True)
        if not sel:
            return
        current = self._read_small_table(self.table_diel)
        for r in sel:
            if 0 <= r < len(current):
                del current[r]
        self.dielectric_entries = current
        self._populate_small_table(self.table_diel, current, title_prefix="Dielectrics")
        self._refresh_segment_dropdowns()
        self._set_dirty(True)

    def _on_small_table_changed(self, *_args) -> 'None':
        if self._populating:
            return


        self._set_dirty(True)
        self._refresh_segment_dropdowns()

    def _show_used_columns(self):
        """Give the room to the columns with a surface or a material in them. Only TYPE 5 needs the last one."""
        used = {column for column in (3, 4, 5)
                if any(self._parse_int_token(seg.properties[column - 1], 0) for seg in self.segments)}
        both = 5 in used or any(str(seg.properties[0]).strip() == "5" for seg in self.segments)
        self.table.narrow = {2, 3, 4, 5} - used if used else {2}
        self.table.setColumnHidden(5, not both)
        self.table.horizontalHeaderItem(4).setText("Material +" if both else "Material")
        self.table.share_width()

    def _apply_neg_mat_editability(self, row: 'int', seg_type: 'str') -> 'None':

        widget = self.table.cellWidget(row, 5)
        if widget is None:
            return
        widget.setEnabled(str(seg_type).strip() == "5")

    def _on_main_table_item_changed(self, item: 'QTableWidgetItem'):
        if self._populating:
            return
        row = item.row()
        col = item.column()
        if row < 0 or row >= len(self.segments):
            return

        seg = self.segments[row]
        text = item.text().strip()


        if col == 0:
            if seg.name == text:
                return
            seg.name = text
            item.setToolTip(f"<pre>{escape(text)}</pre>")
            self._schedule_regions()
        elif col == 2:
            props = self._ensure_prop_len(seg.properties, 5)
            props[1] = text
        self._set_dirty(True)

        if row == self._selected_row:
            self._update_status_label(row)

    def _select_refinement_candidates(self):
        from ghost_backend.geometry.guidance import geometry_refinement_candidates
        candidates = geometry_refinement_candidates(self.get_geometry_snapshot()["segments"])
        self.table.clearSelection()
        for row in candidates:
            self.table.selectionModel().select(self.table.model().index(row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
        self.lbl_status.setText(f"{_segments(candidates)} selected at open ends, bends or junctions.")

    def _refine_selected_segments(self):
        from ghost_backend.geometry.guidance import refined_density
        selected = sorted({index.row() for index in self.table.selectedIndexes()})
        try:
            values = [(row, refined_density(self._ensure_prop_len(self.segments[row].properties, 5)[1])) for row in selected]
        except ValueError as exc:
            QMessageBox.warning(self, "Mesh density", str(exc))
            return
        for row, value in values:
            self.table.item(row, 2).setText(value)
        self.lbl_status.setText(f"Panels doubled on {_segments(values)}.")

    def _reverse_selected_segments(self):
        selected = sorted({index.row() for index in self.table.selectedIndexes()})
        if not selected:
            return

        updates = []
        for row in selected:
            seg = self.segments[row]
            if len(seg.x) != len(seg.y) or len(seg.x) % 2:
                QMessageBox.warning(
                    self, "Reverse segment direction",
                    f"Segment {seg.name} has incomplete coordinate pairs. "
                    "No segments were changed.",
                )
                return
            # Each consecutive pair is a directed line primitive. Reversing
            # both arrays reverses the chain and each primitive's normal.
            updates.append((row, list(reversed(seg.x)), list(reversed(seg.y))))

        lookup = self._ibcs_lookup()
        has_taper = False
        for row in selected:
            props = self._ensure_prop_len(self.segments[row].properties, 5)
            info = lookup.get(self._parse_int_token(props[2], 0), {})
            if (info.get("kind") in ("linear", "cosine", "exp")
                    and info.get("z_start") != info.get("z_end")):
                has_taper = True
        for row, xs, ys in updates:
            seg = self.segments[row]
            seg.x, seg.y = xs, ys
            if row < len(self.segment_lines):
                self.segment_lines[row].set_data(*self._segment_plot_xy(seg))

        self.issue_rows.clear()
        self._set_dirty(True)
        self._refresh_segment_styles()
        self._render_normals()
        self._render_impedance_overlay()
        self._schedule_regions()
        self.canvas.draw_idle()
        self.lbl_status.setText(f"{_segments(updates)} reversed{', with impedance tapers' if has_taper else ''}.")

    def _on_table_selection_changed(self):
        if self._syncing_selection:
            return
        selected = {index.row() for index in self.table.selectedIndexes()}
        row = self.table.currentRow()
        if row not in selected:
            row = min(selected) if selected else -1
        self._apply_selection(row)

    def _apply_selection(self, row: 'int'):
        self._selected_row = row if (row is not None and row >= 0) else None
        self._refresh_segment_styles()
        self._update_status_label(row if row is not None else -1)
        self._render_normals()
        self._inspection_selection_changed()
        self.canvas.draw_idle()

    def _on_plot_pick(self, event):
        if self.action_measure_gap.isChecked() or (self._detail_ax is not None and self._inspection_axes(event.mouseevent) is self._detail_ax):
            return
        line = getattr(event, "artist", None)
        if not line:
            return
        if self.toolbar.mode:
            return
        row = self._hit_test(event.mouseevent)
        if row is None:
            return
        self._syncing_selection = True
        try:
            self.table.selectRow(row)
            self._apply_selection(row)
        finally:
            self._syncing_selection = False

    def _on_plot_button_press(self, event):
        if self._inspection_button_press(event):
            return
        if event.inaxes != self.canvas.ax or self.toolbar.mode:
            return
        modifier_select = event.button == 1 and (event.key in ("control", "shift"))
        if event.button == 3 or modifier_select:
            idx = self._hit_test(event)
            if idx is not None:
                self._syncing_selection = True
                try:
                    self.table.selectRow(idx)
                    self._apply_selection(idx)
                finally:
                    self._syncing_selection = False

    def _hit_test(self, event) -> 'Optional[int]':
        hit = self._nearest_primitive(event)
        return hit["row"] if hit is not None else None

    def _on_plot_scroll(self, event):
        if self._detail_ax is not None and self._inspection_axes(event) is self._detail_ax:
            step = 1 if event.button == "up" else -1
            self.detail_menu.step(step)
            return
        if event.inaxes != self.canvas.ax or event.xdata is None or event.ydata is None:
            return
        base_scale = 1.2 if event.button == "up" else (1 / 1.2)
        self._zoom_at(event.xdata, event.ydata, base_scale)

    def _zoom_at(self, x: 'float', y: 'float', scale: 'float'):
        ax = self.canvas.ax
        xlim = ax.get_xlim()
        ylim = ax.get_ylim()
        w = (xlim[1] - xlim[0]) / scale
        h = (ylim[1] - ylim[0]) / scale
        fx = (x - xlim[0]) / (xlim[1] - xlim[0])
        fy = (y - ylim[0]) / (ylim[1] - ylim[0])
        ax.set_xlim(x - fx * w, x + (1 - fx) * w)
        ax.set_ylim(y - fy * h, y + (1 - fy) * h)
        self.canvas.draw_idle()

    def _refresh_segment_styles(self):
        selected = {index.row() for index in self.table.selectedIndexes()}
        for i, line in enumerate(self.segment_lines):
            if i in selected or (self._selected_row is not None and i == self._selected_row):
                line.set_color("pink")
                line.set_linewidth(2.5)
                line.set_zorder(10)
                continue
            if i in self.issue_rows:
                line.set_color("crimson")
                line.set_linewidth(2.2)
                line.set_zorder(8)
                continue
            base = self.segment_base_colors[i] if i < len(self.segment_base_colors) else "gray"
            line.set_color(base)
            line.set_linewidth(1.5)
            line.set_zorder(3)
        self._apply_material_isolation()

    def _clear_normals(self):
        for art in self.normal_artists:
            try:
                art.remove()
            except Exception:
                pass
        self.normal_artists = []

    def _segment_primitives(self, seg: 'Segment') -> 'List[Tuple[float, float, float, float]]':
        count = min(len(seg.x), len(seg.y))
        n_pairs = count // 2
        out: 'List[Tuple[float, float, float, float]]' = []
        for i in range(n_pairs):
            idx = 2 * i
            out.append((seg.x[idx], seg.y[idx], seg.x[idx + 1], seg.y[idx + 1]))
        return out

    def _segment_plot_xy(self, seg: 'Segment') -> 'Tuple[List[float], List[float]]':
        primitives = self._segment_primitives(seg)
        if not primitives:
            return list(seg.x), list(seg.y)

        xs: 'List[float]' = []
        ys: 'List[float]' = []
        for i, (x1, y1, x2, y2) in enumerate(primitives):
            if i == 0 or (xs[-1], ys[-1]) != (x1, y1):
                if i:
                    xs.append(float("nan"))
                    ys.append(float("nan"))
                xs.append(x1)
                ys.append(y1)
            xs.append(x2)
            ys.append(y2)

        if not xs or not ys:
            return list(seg.x), list(seg.y)
        return xs, ys


    _AIR_COLOR = "#4da6ff"
    _PEC_COLOR = "#6e6e6e"
    _SHEET_COLOR = "#d4a017"
    _DIEL_COLORS = ["#2e9e4f", "#7f5bd4", "#0fa3a3", "#c46a1b", "#b33f8e", "#8a9a1a"]

    def _diel_color(self, flag: 'int') -> 'str':
        return self._DIEL_COLORS[(max(int(flag), 1) - 1) % len(self._DIEL_COLORS)]

    def _update_sheet_classification(self):
        # Only a load or a segment type edit can change this set.
        kinds = {self._parse_int_token(seg.properties[0], -1) if seg.properties else -1
                 for seg in self.segments}
        self._only_sheet_and_pec = kinds == {1, 2}

    def _segment_side_materials(self, seg: 'Segment') -> 'Tuple[str, str, str, str]':
        """Return (front_label, front_color, back_label, back_color)."""

        props = self._ensure_prop_len(seg.properties, 5)
        seg_type = self._parse_int_token(props[0], 2)
        pos_mat = self._parse_int_token(props[3], 0)
        neg_mat = self._parse_int_token(props[4], 0)
        if seg_type == 1:
            return "air", self._SHEET_COLOR, "air", self._SHEET_COLOR
        if seg_type == 2:
            if self._only_sheet_and_pec and self.geometry_mode() == "bor":
                # The BoR solver treats PEC portions of a transmitting sheet
                # as zero-Z sheet, with air on both sides.
                return "air", self._AIR_COLOR, "air", self._AIR_COLOR
            return "air", self._AIR_COLOR, "PEC", self._PEC_COLOR
        if seg_type == 3:
            return "air", self._AIR_COLOR, f"d{pos_mat}", self._diel_color(pos_mat)
        if seg_type == 4:
            return f"d{pos_mat}", self._diel_color(pos_mat), "PEC", self._PEC_COLOR
        if seg_type == 5:
            return f"d{pos_mat}", self._diel_color(pos_mat), f"d{neg_mat}", self._diel_color(neg_mat)
        return "?", "magenta", "?", "magenta"

    def _render_normals(self, ax=None):
        main = ax is None
        if main:
            self._clear_normals()
            self._normal_view = self._preview_view_key()
            self._detail_dirty = True
        artists = self.normal_artists if main else []
        if self.normals_menu.value() is None or not self.segments:
            return artists
        from ghost_backend.geometry.preview import select_normal_samples, visible_segment_midpoint
        ax = self.canvas.ax if main else ax
        ax.apply_aspect()
        if main:
            self._normal_view = self._preview_view_key()
        transform, inverse = ax.transData, ax.transData.inverted()
        selected = {i.row() for i in self.table.selectedIndexes()}
        if self._selected_row is not None:
            selected.add(self._selected_row)
        scope = self.normals_menu.value()
        candidates = []
        bounds = (ax.bbox.x0, ax.bbox.y0, ax.bbox.x1, ax.bbox.y1)
        for row, seg in enumerate(self.segments):
            if not self._inspection_row_matches(row):
                continue
            if scope == "selected" and row not in selected:
                continue
            front_label, front_color, back_label, back_color = self._segment_side_materials(seg)
            for x1, y1, x2, y2 in self._segment_primitives(seg):
                dx, dy = x2 - x1, y2 - y1
                length = math.hypot(dx, dy)
                if not math.isfinite(length) or length <= 1e-12:
                    continue
                start_px, end_px = transform.transform([(x1, y1), (x2, y2)])
                clipped = visible_segment_midpoint(start_px, end_px, bounds)
                if clipped is None:
                    continue
                if all(bounds[0] <= p[0] <= bounds[2] and bounds[1] <= p[1] <= bounds[3]
                       for p in (start_px, end_px)):
                    mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
                else:
                    mx, my = inverse.transform(clipped)
                center = transform.transform((mx, my))
                nx, ny = -dy / length, dx / length
                # Transform a direction without translation: subtracting two
                # transformed positions introduces noise in zero components.
                matrix = transform.get_affine().get_matrix()
                screen_length = math.hypot(matrix[0, 0] * nx + matrix[0, 1] * ny,
                                           matrix[1, 0] * nx + matrix[1, 1] * ny)
                if screen_length <= 0:
                    continue
                arrow_dx, arrow_dy = nx * 18 / screen_length, ny * 18 / screen_length
                back = (mx - nx * 7 / screen_length, my - ny * 7 / screen_length)
                candidates.append(dict(row=row, midpoint=tuple(center),
                    priority=0 if row in selected else (1 if row in self.issue_rows else 2),
                    arrow=(mx, my, arrow_dx, arrow_dy), tick=((mx, my), tuple(back)),
                    front="crimson" if row in self.issue_rows else front_color, back=back_color))
        samples = candidates if scope == "all" else select_normal_samples(candidates, min_spacing=38, bounds=bounds)
        if samples:
            x, y, u, v = zip(*(sample["arrow"] for sample in samples))
            artists.append(ax.quiver(x, y, u, v, angles="xy", scale_units="xy",
                scale=1, color=[s["front"] for s in samples], units="dots", width=1.3,
                headwidth=4, headlength=5, alpha=.95, zorder=12))
            collection = LineCollection([s["tick"] for s in samples],
                colors=[s["back"] for s in samples], linewidths=1.6, alpha=.9, zorder=12)
            ax.add_collection(collection, autolim=False)
            artists.append(collection)
        if main and self._selected_row is not None and 0 <= self._selected_row < len(self.segments):
            seg = self.segments[self._selected_row]
            front, front_color, back, _ = self._segment_side_materials(seg)
            artists.append(ax.text(.01, .99,
                f"{seg.name}: arrow into {front} | behind {back}", transform=ax.transAxes,
                va="top", fontsize=8, color="#222222",
                bbox={"boxstyle": "round,pad=.3", "fc": "white", "ec": front_color, "alpha": .95},
                zorder=15))
        return artists

    def _on_normals_changed(self):
        self._render_normals()
        self.canvas.draw_idle()


    # ------------------------------------------------------- region preview

    def _schedule_regions(self):
        # Every geometry, label, direction and mode change passes through here.
        if self.action_fill_materials.isChecked() or self.region_artists:
            self._region_timer.start()

    def _region_signature(self):
        return (self.geometry_mode(), self._fastener, self.geometry_units(), tuple(
            (seg.name, tuple(self._ensure_prop_len(seg.properties, 5)), tuple(seg.x), tuple(seg.y))
            for seg in self.segments))

    def _current_region_report(self):
        """The shared region analysis (geometry.regions), recomputed only on change."""
        from ghost_backend.geometry.regions import analyze_regions, primitives_from_editor_segments
        key = self._region_signature()
        if key != self._region_key:
            mode = self.geometry_mode()
            meters_scale, segments = self._meters_per_unit(), self.segments
            if self._fastener:
                from ghost_backend.bor.fastener import closing_segments
                try:
                    segments = [*segments, *closing_segments(segments, meters_scale)]
                except (IndexError, KeyError, TypeError, ValueError):
                    pass                        # still being drawn
            self._region_report = analyze_regions(
                primitives_from_editor_segments(segments, mode=mode), mode=mode,
                tol=1e-9 / meters_scale if mode == "bor" else None,
                meters_scale=meters_scale)
            self._region_key = key
        return self._region_report

    def _clear_regions(self):
        for art in self.region_artists:
            try:
                art.remove()
            except Exception:
                pass
        self.region_artists = []
        self._region_hover = []

    def _region_color(self, medium):
        return self._PEC_COLOR if medium[0] == "conductor" else self._diel_color(medium[1])

    def _isolated_medium(self):
        """The regions.py medium chosen in the Material filter, or None for all.

        The filter lists side labels from _segment_side_materials ("air",
        "PEC", "d<flag>"); a label with no medium (for example "?") is returned
        as False, which matches no region.
        """
        from ghost_backend.geometry.regions import AIR, CONDUCTOR, dielectric
        target = self.material_menu.value() if hasattr(self, "material_menu") else None
        if target is None:
            return None
        if target == "air":
            return AIR
        if target == "PEC":
            return CONDUCTOR
        if target.startswith("d") and target[1:].isdigit():
            return dielectric(int(target[1:]))
        return False

    def _draw_region_patches(self, ax, *, legend=False):
        """Shade regions with compound paths (outline plus explicit holes).

        Each region is one path whose holes are separate subpaths of opposite
        winding, so a 25 um coating ring is filled as a ring and its core
        stays visible. The Material filter shades only its medium (others are
        faint with Faint context, else hidden); conflicts and open ends always
        show. Returns (artists, [(artist, message)] for hover).
        """
        from matplotlib.legend import Legend
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch, PathPatch
        from matplotlib.path import Path as MplPath
        from ghost_backend.geometry.regions import medium_name
        report = self._current_region_report()
        isolated = self._isolated_medium()
        context = isolated is not None and self.action_faint_context.isChecked()
        artists, hover, legend_items = [], [], {}

        def compound(rings):
            vertices, codes = [], []
            for ring in rings:
                if len(ring) < 3:
                    continue
                vertices.extend(list(ring) + [ring[0]])
                codes.extend([MplPath.MOVETO] + [MplPath.LINETO] * (len(ring) - 1) + [MplPath.CLOSEPOLY])
            return MplPath(vertices, codes) if vertices else None

        for region in report.regions:
            conflict = report.conflicts[region.conflict] if region.conflict is not None else None
            if conflict is None and (region.medium is None or region.medium[0] == "air"):
                continue
            matches = isolated is None or region.medium == isolated
            if conflict is None and not matches and not context:
                continue
            if region.unbounded:
                # The exterior cannot be hatched; outline the bodies it surrounds.
                path = compound(region.holes)
                style = dict(facecolor="none", edgecolor="red", linewidth=2.0)
            elif conflict is not None:
                path = compound([region.outer] + region.holes)
                style = dict(facecolor=(1.0, 0.85, 0.85, 0.55), edgecolor="red",
                             linewidth=1.5, hatch="////")
            else:
                path = compound([region.outer] + region.holes)
                style = dict(facecolor=self._region_color(region.medium), edgecolor="none",
                             alpha=0.45 if matches else 0.08, linewidth=0)
                if matches:
                    legend_items[medium_name(region.medium)] = (region.medium, style["facecolor"])
            if path is None:
                continue
            patch = PathPatch(path, zorder=0.8, **style)
            patch.set_gid("region-conflict" if conflict is not None
                          else f"region-{medium_name(region.medium)}")
            ax.add_patch(patch)
            artists.append(patch)
            if conflict is not None:
                hover.append((patch, conflict.message))
                legend_items["conflict"] = (None, "red")
        # A conflict inside a thin layer (0.001 in) is narrower than a pixel at
        # full view, and its hatch sits under the segment lines: mark each
        # conflict location with a fixed-size marker so it is always visible.
        conflicts = [c for c in report.conflicts if c.location is not None]
        if conflicts:
            spots = ax.scatter([c.location[0] for c in conflicts], [c.location[1] for c in conflicts],
                               marker="o", s=140, facecolors="none", edgecolors="red",
                               linewidths=2.0, zorder=13)
            spots.set_gid("region-conflict-marker")
            artists.append(spots)
            hover.extend(((spots, index), c.message) for index, c in enumerate(conflicts))
            legend_items["conflict"] = (None, "red")
        failures = [f for f in report.closure_failures if f.explained_by is None]
        if failures:
            marks = ax.scatter([f.point[0] for f in failures], [f.point[1] for f in failures],
                               marker="x", s=60, color="red", linewidths=2, zorder=13)
            marks.set_gid("region-open-end")
            artists.append(marks)
            hover.extend(((marks, index), f.message) for index, f in enumerate(failures))
            legend_items["open boundary"] = (None, "x")
        if legend and legend_items:
            def order(item):
                medium = item[1][0]
                if medium is None:
                    return (2, item[0])
                return (0, 0) if medium[0] == "conductor" else (1, medium[1])
            handles, labels = [], []
            for label, (_medium, color) in sorted(legend_items.items(), key=order):
                if label == "conflict":
                    handles.append(Patch(facecolor=(1.0, 0.85, 0.85), edgecolor="red", hatch="////"))
                elif label == "open boundary":
                    handles.append(Line2D([], [], marker="x", color="red", linestyle="none"))
                else:
                    handles.append(Patch(facecolor=color, alpha=0.45))
                labels.append(label)
            # A separate artist, so it never replaces another overlay's legend.
            key = Legend(ax, handles, labels, loc="lower right", fontsize=7, framealpha=.9,
                         title="Regions", title_fontsize=7)
            key.set_zorder(14)
            ax.add_artist(key)
            artists.append(key)
        return artists, hover

    def _render_regions(self):
        self._region_timer.stop()
        self._clear_regions()
        self._detail_dirty = True
        if not self.action_fill_materials.isChecked() or not self.segments:
            self.canvas.draw_idle()
            return
        self.region_artists, self._region_hover = self._draw_region_patches(self.canvas.ax, legend=True)
        problems = [item.message for item in self._region_report.error_items()]
        if problems:
            more = f" ({len(problems) - 1} more red marks)" if len(problems) > 1 else ""
            self.lbl_status.setText(f"Regions: {problems[0]}{more}")
        elif self.lbl_status.text().startswith("Regions:"):
            self.lbl_status.setText("")
        self.canvas.draw_idle()

    def _on_fill_materials_toggled(self, checked: 'bool'):
        _ = checked
        self._render_regions()

    def _on_region_hover(self, event):
        if not self._region_hover or event.inaxes is not self.canvas.ax:
            if self.canvas.toolTip():
                self.canvas.setToolTip("")
            return
        message = ""
        for artist, text in self._region_hover:
            if isinstance(artist, tuple):
                marks, index = artist
                px, py = self.canvas.ax.transData.transform(marks.get_offsets()[index])
                if math.hypot(px - event.x, py - event.y) <= 8:
                    message = text
                    break
            elif artist.contains_point((event.x, event.y)):
                message = text
                break
        if message != self.canvas.toolTip():
            self.canvas.setToolTip(message)


    def _ibcs_lookup(self) -> 'Dict[int, Dict[str, Any]]':
        """Build a {flag: info} map from the live IBCS table.

        info keys: 'kind' ('linear'/'cosine'/'exp'/'tabulated'/'undefined'),
                   'z_start' (complex), 'z_end' (complex), 'raw' (token row).
        """
        rows = self._read_small_table(self.table_ibc)
        out: 'Dict[int, Dict[str, Any]]' = {}
        for row in rows:
            if not row:
                continue
            flag = self._parse_int_token(row[0], 0)
            if flag <= 0:
                continue
            if len(row) >= 2 and row[1].lower() == "thin_dielectric":
                out[flag] = {"kind": "thin_dielectric", "z_start": None, "z_end": None, "raw": row}
                continue
            if is_tabulated_row(row):
                out[flag] = {
                    "kind": "tabulated",
                    "filename": material_filename_from_row(row),
                    "z_start": None,
                    "z_end": None,
                    "raw": row,
                }
                continue
            if is_ibc_inline_row(row):
                kind = str(row[1]).strip().lower()
                r_s = self._parse_float_token(row[2], 0.0)
                x_s = self._parse_float_token(row[3], 0.0)
                if kind == "constant":
                    z_s = complex(r_s, x_s)
                    z_e = z_s
                else:
                    r_e = self._parse_float_token(row[4], 0.0)
                    x_e = self._parse_float_token(row[5], 0.0)
                    z_s = complex(r_s, x_s)
                    z_e = complex(r_e, x_e)
                out[flag] = {
                    "kind": kind,
                    "z_start": z_s,
                    "z_end": z_e,
                    "raw": row,
                }
                continue
            out[flag] = {"kind": "undefined", "z_start": None, "z_end": None, "raw": row}
        return out

    def _format_z(self, z: 'Optional[complex]') -> 'str':
        if z is None:
            return "?"
        return f"{z.real:g}{'+' if z.imag >= 0 else '-'}{abs(z.imag):g}j ohm"

    def _resolve_segment_bc(self, seg: 'Segment', lookup: 'Optional[Dict[int, Dict[str, Any]]]' = None) -> 'str':
        """Human-readable resolved boundary condition for a segment."""
        props = list(seg.properties)
        seg_type = self._parse_int_token(props[0] if props else "", -1)
        ibc = self._parse_int_token(props[2] if len(props) >= 3 else "", 0)
        pos_mat = self._parse_int_token(props[3] if len(props) >= 4 else "", 0)
        neg_mat = self._parse_int_token(props[4] if len(props) >= 5 else "", 0)


        if seg_type == 1:
            base = "TYPE 1 . free-floating sheet"
        elif seg_type == 2:
            base = "TYPE 2 . PEC" if ibc == 0 else "TYPE 2 . IBC-coated PEC"
        elif seg_type in (3, 4, 5):
            dstr = f"pos_mat={pos_mat}" + (f", neg_mat={neg_mat}" if seg_type == 5 else "")
            base = f"TYPE {seg_type} . dielectric interface ({dstr})"
        else:
            base = f"TYPE {seg_type}"

        if ibc == 0:
            return base
        lut = lookup if lookup is not None else self._ibcs_lookup()
        info = lut.get(ibc)
        if info is None:
            return f"{base}  |  IBC {ibc} (NOT DEFINED)"
        kind = info["kind"]
        if kind == "thin_dielectric":
            row = info["raw"]
            try:
                thickness = float(row[2])
            except (ValueError, IndexError):
                return f"{base} | malformed thin layer"
            return f"{base}  |  thin layer {thickness:.6g} {self._geometry_unit_label()}, dielectric {row[3]}" if len(row) == 4 else f"{base} | malformed thin layer"
        if kind == "tabulated":
            return (
                f"{base}  |  IBC {ibc} -> tabulated "
                f"({info.get('filename', '?')})"
            )
        if kind == "undefined":
            return f"{base}  |  IBC {ibc} (malformed row)"
        z1, z2 = info["z_start"], info["z_end"]
        if z1 == z2:
            return f"{base}  |  IBC {ibc} -> constant {self._format_z(z1)}"
        return (
            f"{base}  |  IBC {ibc} -> taper({kind})  "
            f"start {self._format_z(z1)}  ->  end {self._format_z(z2)}"
        )

    def _z_to_color(self, z: 'Optional[complex]', z_ref_mag: 'float') -> 'Tuple[float, float, float]':
        """Map an impedance value to an RGB color.

        * |Z| near zero  -> near-black (PEC-like)
        * |Z| near 377 ohm -> mid-blue (free-space-like)
        * |Z| large      -> light blue / washed out
        Reactance tints warm (|X| large -> toward magenta).
        """
        if z is None:
            return (0.55, 0.55, 0.55)
        mag = abs(z)

        t = min(1.0, mag / max(1.0, 2.0 * 377.0))

        r = 0.05 + 0.75 * t
        g = 0.10 + 0.55 * t
        b = 0.25 + 0.70 * (1.0 - abs(t - 0.5) * 2.0)

        if mag > 1e-12:
            react_frac = min(1.0, abs(z.imag) / mag)
            r = min(1.0, r + 0.25 * react_frac)
        return (r, g, b)

    def _clear_impedance_overlay(self):
        for artist in self.impedance_artists:
            try:
                artist.remove()
            except Exception:
                pass
        self.impedance_artists = []

    def _render_impedance_overlay(self):
        self._clear_impedance_overlay()
        self._detail_dirty = True
        if not self.action_show_impedance.isChecked() or not self.segments:
            return
        ax = self.canvas.ax
        all_x = [x for seg in self.segments for x in seg.x]
        all_y = [y for seg in self.segments for y in seg.y]
        if not all_x or not all_y:
            return
        diag = max(((max(all_x) - min(all_x)) ** 2 + (max(all_y) - min(all_y)) ** 2) ** 0.5, 1.0)
        marker_size = max(4.0, 0.015 * diag * 100)

        lookup = self._ibcs_lookup()

        for row, seg in enumerate(self.segments):
            if not self._inspection_row_matches(row):
                continue
            primitives = self._segment_primitives(seg)
            if not primitives:
                continue
            props = list(seg.properties)
            seg_type = self._parse_int_token(props[0] if props else "", -1)
            ibc = self._parse_int_token(props[2] if len(props) >= 3 else "", 0)


            if seg_type in (1, 2, 3, 4, 5) and ibc != 0 and ibc in lookup:
                info = lookup[ibc]
                if info["kind"] == "tabulated":
                    c_start = c_end = (0.95, 0.55, 0.10)
                else:
                    c_start = self._z_to_color(info["z_start"], 377.0)
                    c_end = self._z_to_color(info["z_end"], 377.0)
            elif seg_type in (1, 2, 3, 4, 5) and ibc == 0:

                c_start = c_end = (0.05, 0.05, 0.08)
            else:
                c_start = c_end = (0.55, 0.55, 0.55)


            seg_lens = []
            for x1, y1, x2, y2 in primitives:
                seg_lens.append(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)
            total_len = sum(seg_lens) or 1.0
            cum = 0.0
            SAMPLES_PER_PRIM = 12
            for (x1, y1, x2, y2), L in zip(primitives, seg_lens):
                s0 = cum / total_len
                s1 = (cum + L) / total_len
                cum += L


                for k in range(SAMPLES_PER_PRIM):
                    u0 = k / SAMPLES_PER_PRIM
                    u1 = (k + 1) / SAMPLES_PER_PRIM
                    px0 = x1 + u0 * (x2 - x1); py0 = y1 + u0 * (y2 - y1)
                    px1 = x1 + u1 * (x2 - x1); py1 = y1 + u1 * (y2 - y1)

                    s_mid = s0 + 0.5 * (u0 + u1) * (s1 - s0)
                    cr = c_start[0] + s_mid * (c_end[0] - c_start[0])
                    cg = c_start[1] + s_mid * (c_end[1] - c_start[1])
                    cb = c_start[2] + s_mid * (c_end[2] - c_start[2])
                    line = ax.plot(
                        [px0, px1], [py0, py1],
                        color=(cr, cg, cb), lw=4.0, solid_capstyle="butt",
                        alpha=0.7, zorder=8,
                    )
                    self.impedance_artists.extend(line)


            sx, sy, _, _ = primitives[0]
            _, _, ex, ey = primitives[-1]
            m_start = ax.scatter([sx], [sy], s=marker_size, marker="o",
                                  facecolor="#1f9e3c", edgecolor="black", lw=0.6, zorder=13)
            m_end = ax.scatter([ex], [ey], s=marker_size, marker="o",
                                facecolor="#d93023", edgecolor="black", lw=0.6, zorder=13)
            self.impedance_artists.append(m_start)
            self.impedance_artists.append(m_end)

    def _on_show_impedance_toggled(self, checked: 'bool'):
        _ = checked
        self._render_impedance_overlay()
        self.canvas.draw_idle()

    def _update_status_label(self, row: 'int'):
        if row < 0 or row >= len(self.segments):
            self.lbl_status.setText("")
            return
        seg = self.segments[row]
        self.lbl_status.setText(f"{seg.name}  |  {self._resolve_segment_bc(seg)}")

    def _parse_int_token(self, token: 'str', default: 'int' = 0) -> 'int':
        text = (token or "").strip().lower()
        if not text:
            return default
        if text.startswith("mat."):
            text = text.split("mat.", 1)[1]
        try:
            return int(float(text))
        except ValueError:
            return default

    def _parse_float_token(self, token: 'str', default: 'float' = 0.0) -> 'float':
        text = (token or "").strip()
        if not text:
            return default
        try:
            return float(text)
        except ValueError:
            return default

    def _cancel_validation(self, *_):
        self._validation_version += 1
        self.issue_rows.clear()
        self.validation_results.hide()
        self.validation_results.setRowCount(0)
        self._refresh_segment_styles()
        if self._validation_worker is not None:
            self._validation_worker.abort.set()

    def validate_geometry(self):
        if self._validation_worker is not None:
            self._cancel_validation()
            self.lbl_status.setText('Canceling validation...')
            return
        from ghost_backend.geometry.validation import GeometryAudit
        material_dir = os.path.dirname(os.path.abspath(self.loaded_path)) if self.loaded_path else os.getcwd()
        worker = _GeometryValidationWorker()
        worker.audit = GeometryAudit(copy.deepcopy(self.segments),
            self._read_small_table(self.table_ibc), self._read_small_table(self.table_diel),
            material_dir, worker.checkpoint, mode=self.geometry_mode(),
            meters_scale=self._meters_per_unit(), fastener=self._fastener)
        worker.version = self._validation_version
        self._validation_worker = worker
        worker.ready.connect(self._validation_ready)
        worker.failed.connect(self._validation_failed)
        worker.finished.connect(self._validation_finished)
        worker.finished.connect(worker.deleteLater)
        self.destroyed.connect(worker.abort.set)
        self.btn_validate.setText('Cancel validation')
        self.lbl_status.setText('Validating\u2026')
        worker.start()

    def _validation_finished(self):
        self._validation_worker = None
        self.btn_validate.setText('Validate')

    def _validation_failed(self, message):
        self.lbl_status.setText(message)

    def _validation_ready(self, version, result):
        if version != self._validation_version:
            self.lbl_status.setText('The geometry changed meanwhile. Validate again.')
            return
        findings, issue_rows = result
        if self.geometry_mode() == "2d" and looks_like_half_outline(self.get_geometry_snapshot()):
            findings = [("WARN", -1, HALF_OUTLINE), *findings]
        elif self.geometry_mode() == "bor" and not self._fastener and looks_like_fastener(
                self.get_geometry_snapshot(), self._meters_per_unit()):
            findings = [("ERROR", -1, FASTENER), *findings]
        grouped = {"ERROR": [], "WARN": [], "INFO": []}
        for finding in findings:
            grouped[finding[0]].append(finding)
        ordered = [finding for group in grouped.values() for finding in group]
        self.validation_results.setRowCount(len(ordered))
        for index, (level, source_row, message) in enumerate(ordered):
            for column, value in enumerate((level, str(source_row + 1) if source_row >= 0 else "-", message)):
                item = QTableWidgetItem(value)
                item.setToolTip(message)
                item.setData(Qt.UserRole, source_row)
                self.validation_results.setItem(index, column, item)
        self.validation_results.resizeRowsToContents()
        self.validation_results.setVisible(bool(ordered))
        self.issue_rows = issue_rows
        self._refresh_segment_styles()
        self._render_normals()
        self._schedule_regions()
        self.canvas.draw_idle()

        dialog = _GeometryValidationDialog(self, grouped)
        dialog.locate_row.connect(self._locate_validation_row)
        self.geometry_changed.connect(dialog.reject)
        self.lbl_status.setText(dialog.summary)
        dialog.open()

    def save_geo(self):
        default_name = self.loaded_path or f"geometry{self._last_ext}"
        fname, selected_filter = QFileDialog.getSaveFileName(
            self, "Save Geometry File", default_name, "Geometry Files (*.geo);;All Files (*)"
        )
        if not fname:
            return False
        fname = self._ensure_extension(fname, selected_filter)
        self._last_ext = os.path.splitext(fname)[1].lower()
        ibcs_rows = self._read_small_table(self.table_ibc)
        dielectric_rows = self._read_small_table(self.table_diel)
        try:
            text = build_geometry_text(self.title, self.segments, ibcs_rows, dielectric_rows)
        except ValueError as e:
            QMessageBox.warning(self, "Warning", str(e))
            return False

        target = Path(fname).expanduser().resolve(strict=False)
        source_geometry = (
            Path(self.loaded_path).expanduser().resolve(strict=False)
            if self.loaded_path
            else None
        )
        source_folder = source_geometry.parent if source_geometry else None


        material_names: 'Dict[str, str]' = {}
        try:
            for row in list(ibcs_rows) + list(dielectric_rows):
                name = material_filename_from_row(row)
                if name is None:
                    continue
                key = name.casefold()
                previous_name = material_names.get(key)
                if previous_name is not None and previous_name != name:
                    raise ValueError(
                        "Material filenames that differ only by letter case "
                        f"are not portable: {previous_name!r} and {name!r}."
                    )
                material_names[key] = name

            target_folder_key = os.path.normcase(str(target.parent))
            source_folder_key = (
                os.path.normcase(str(source_folder))
                if source_folder is not None
                else None
            )
            sidecar_copies: 'List[Tuple[Path, Path]]' = []
            for name in sorted(material_names.values(), key=str.casefold):
                destination = target.parent / name
                if source_folder_key == target_folder_key:
                    if not destination.is_file():
                        raise FileNotFoundError(
                            f"Referenced material sidecar is missing beside "
                            f"the geometry: {destination}"
                        )
                    continue
                if source_folder is None:


                    if not destination.is_file():
                        raise FileNotFoundError(
                            f"Referenced material sidecar is not in the save "
                            f"directory: {destination}"
                        )
                    continue

                source = source_folder / name
                if not source.is_file():
                    raise FileNotFoundError(
                        f"Referenced material sidecar is missing beside the "
                        f"current geometry: {source}"
                    )
                if destination.exists() and not destination.is_file():
                    raise OSError(
                        f"Material sidecar target is not a regular file: "
                        f"{destination}"
                    )
                sidecar_copies.append((source, destination))
        except Exception as e:
            QMessageBox.critical(
                self,
                "Geometry Save Blocked",
                f"Could not preserve the geometry's material sidecars:\n{e}",
            )
            return False

        replacements = [
            destination
            for _source, destination in sidecar_copies
            if destination.exists()
        ]
        if replacements:
            buttons = getattr(QMessageBox, "StandardButton", QMessageBox)
            shown = "\n".join(f"  - {path.name}" for path in replacements[:12])
            if len(replacements) > 12:
                shown += f"\n  - ... and {len(replacements) - 12} more"
            answer = QMessageBox.question(
                self,
                "Replace Material Sidecars?",
                "Saving this geometry in the selected directory also needs "
                "to replace these material files:\n\n"
                f"{shown}\n\n"
                "Replace them with the versions beside the current geometry?",
                buttons.Yes | buttons.No,
                buttons.No,
            )
            if answer != buttons.Yes:
                return False

        transaction = AtomicFileTransaction()
        try:


            for source, destination in sidecar_copies:
                transaction.stage_copy(source, destination)
            transaction.stage_text(text, target)
            transaction.publish()
        except Exception as e:
            try:
                transaction.abort()
            except Exception as rollback_error:
                QMessageBox.critical(
                    self,
                    "Geometry Save Failed",
                    f"Failed to save file: {e}\n\n"
                    f"Rollback also reported: {rollback_error}",
                )
                return False
            QMessageBox.critical(self, "Error", f"Failed to save file: {e}")
            return False
        transaction.commit()
        self.loaded_path = str(target)
        self._loaded_stamp = self._stamp(target)
        self._set_dirty(False)
        self.file_changed.emit()
        self.lbl_status.setText(f"Saved {target.name}.")
        return True

    def _read_small_table(self, table: 'QTableWidget') -> 'List[List[str]]':
        rows: 'List[List[str]]' = []
        for r in range(table.rowCount()):
            tokens: 'List[str]' = []
            for c in range(table.columnCount()):
                widget = table.cellWidget(r, c)
                if isinstance(widget, QComboBox):
                    data = widget.currentData()
                    val = str(data) if data is not None else widget.currentText().strip()
                else:
                    item = table.item(r, c)
                    val = item.text().strip() if item else ""
                tokens.append(val)
            while tokens and tokens[-1] == "":
                tokens.pop()
            if tokens:
                rows.append(tokens)
        return rows

    def _ensure_extension(self, fname: 'str', selected_filter: 'str') -> 'str':
        root, ext = os.path.splitext(fname)
        ext = ext.lower()
        if ext in (".geo", ".txt"):
            return fname
        filt = (selected_filter or "").lower()
        if ".geo" in filt:
            return root + ".geo"
        if ".txt" in filt:
            return root + ".txt"
        return root + ".geo"

    def get_geometry_snapshot(self) -> 'Dict[str, Any]':
        ibcs_rows = self._read_small_table(self.table_ibc)
        dielectric_rows = self._read_small_table(self.table_diel)
        snapshot = build_geometry_snapshot(
            self.title,
            self.segments,
            ibcs_rows,
            dielectric_rows,
        )
        snapshot["source_path"] = self.loaded_path
        return snapshot
