"""Geometry inspection controls; all state here is view-only."""
import math
import copy
import threading

try:
    from PySide6.QtCore import Qt, QThread, Signal
    from PySide6.QtGui import QActionGroup
    from PySide6.QtWidgets import QMenu
except ImportError:
    from PySide2.QtCore import Qt, QThread, Signal
    from PySide2.QtWidgets import QActionGroup, QMenu

from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, ConnectionPatch
from ghost_backend.geometry.measurements import point_to_primitive, closest_segment_points
from ghost_backend.runs.setup import body_size


class ChoiceMenu(QMenu):
    """A submenu with one checked choice, or the first one as long as none was made."""
    changed = Signal()

    def __init__(self, title, choices, parent=None):
        super().__init__(title, parent)
        self.setToolTipsVisible(True)
        self._group = QActionGroup(self)
        self._group.triggered.connect(lambda _: self.changed.emit())
        self._end = self.addSeparator()
        self.set_choices(choices)

    def set_choices(self, choices):
        """Show these (text, value) pairs. The checked value stays checked if it is among them."""
        previous = self.value()
        for action in self._group.actions():
            self._group.removeAction(action)
            self.removeAction(action)
            action.deleteLater()
        for text, value in choices:
            action = self._group.addAction(text)
            action.setCheckable(True)
            action.setData(value)
            self.insertAction(self._end, action)
        actions = self._group.actions()
        next((action for action in actions if action.data() == previous), actions[0]).setChecked(True)

    def value(self):
        action = self._group.checkedAction()
        return action.data() if action is not None else None

    def choose(self, value):
        action = next(action for action in self._group.actions() if action.data() == value)
        if not action.isChecked():
            action.trigger()

    def step(self, steps):
        """Go so many choices on, without leaving those that have a value."""
        values = [action.data() for action in self._group.actions() if action.data() is not None]
        self.choose(values[max(0, min(len(values) - 1, values.index(self.value()) + steps))])


class _GapWorker(QThread):
    ready = Signal(int, object)
    failed = Signal(int, str)
    active = set()

    def __init__(self, version, rows, segments):
        super().__init__()
        self.version, self.rows, self.segments = version, rows, segments
        self.abort = threading.Event()
        self.active.add(self)
        self.finished.connect(lambda: self.active.discard(self))

    def checkpoint(self):
        if self.abort.is_set():
            raise InterruptedError("Minimum gap canceled.")

    def run(self):
        try:
            result = closest_segment_points(*self.segments, checkpoint=self.checkpoint)
            self.checkpoint()
            self.ready.emit(self.version, (self.rows, result))
        except Exception as exc:
            self.failed.emit(self.version, str(exc))


class GeometryInspectionMixin:
    _MIN_GAP = "Smallest gap of two selected segments"

    def _init_inspection(self, view_menu, measure_menu):
        self._gap_anchor = None
        self._gap_version = 0
        self._gap_worker = None
        self._gap_result = None
        self._gap_artists = []
        self._detail_ax = None
        self._detail_center = None
        self._detail_sources = []
        self._detail_dirty = True
        self._detail_view = None

        self.material_menu = ChoiceMenu("Material", [("All", None)], self)
        self.action_faint_context = self.material_menu.addAction("Others faint")
        self.action_faint_context.setCheckable(True)
        self.action_faint_context.setChecked(True)
        self.action_faint_context.setToolTip("Only the boundaries of the chosen material can be picked.")
        self.detail_menu = ChoiceMenu("Detail inset", [("Off", None)] + [(f"{zoom}\u00d7", zoom) for zoom in (8, 20, 50)], self)
        self.detail_menu.setToolTip("Click the plot to move the detail. Scroll inside it to change its magnification.")
        for menu in (self.material_menu, self.detail_menu):
            view_menu.addMenu(menu)

        self.action_measure_gap = measure_menu.addAction("Gap between two boundaries")
        self.action_measure_gap.setCheckable(True)
        self.action_measure_gap.setToolTip("From the point clicked on the first boundary to the nearest point of the second.")
        self.action_min_gap = measure_menu.addAction(self._MIN_GAP)
        self.action_min_gap.setEnabled(False)
        self.action_clear_gap = measure_menu.addAction("Clear")

        self.material_menu.changed.connect(self._on_isolation_changed)
        self.action_faint_context.toggled.connect(self._on_isolation_changed)
        self.detail_menu.changed.connect(self._on_detail_changed)
        self.action_measure_gap.toggled.connect(self._on_measure_gap_toggled)
        self.action_min_gap.triggered.connect(self._measure_selected_gap)
        self.action_clear_gap.triggered.connect(self._clear_gap)
        self.cmb_geometry_units.currentTextChanged.connect(self._inspection_units_changed)
        self.geometry_changed.connect(self._inspection_geometry_changed)
        self.geometry_changed.connect(self._update_size)
        self.cmb_geometry_mode.currentIndexChanged.connect(self._update_size)
        self.cmb_geometry_units.currentTextChanged.connect(self._update_size)
        self.cmb_geometry_mode.currentIndexChanged.connect(self._inspection_geometry_changed)
        self.canvas.mpl_connect("key_press_event", self._inspection_key_press)

    def geometry_units(self):
        return self.cmb_geometry_units.currentText()

    def set_geometry_units(self, units):
        if str(units).lower() not in ("inches", "meters"):
            raise ValueError("Geometry units must be inches or meters.")
        self.cmb_geometry_units.setCurrentText(str(units).lower())

    def _update_size(self, *_):
        self.lbl_size.setText(body_size([x for segment in self.segments for x in segment.x],
                                        [y for segment in self.segments for y in segment.y],
                                        self.geometry_units(), round_body=self.geometry_mode() == "bor"))

    def _geometry_unit_label(self):
        return "in" if self.geometry_units() == "inches" else "m"

    def _inspection_units_changed(self, *_):
        self._schedule_regions()
        self._cancel_validation()
        self._update_geometry_axes()
        self._update_thickness_header()
        if self._selected_row is not None:
            self._update_status_label(self._selected_row)
        self._update_gap_label()
        self._render_gap()
        self._detail_dirty = True
        self.canvas.draw_idle()

    def _refresh_material_choices(self):
        labels = set()
        for segment in self.segments:
            front, _, back, _ = self._segment_side_materials(segment)
            labels.update((front, back))
        labels = sorted(labels, key=lambda label: (label not in ("air", "PEC"), label))
        self.material_menu.set_choices([("All", None)] + [(label, label) for label in labels])

    def _inspection_row_matches(self, row):
        if not hasattr(self, "material_menu"):
            return True
        target = self.material_menu.value()
        if target is None:
            return True
        front, _, back, _ = self._segment_side_materials(self.segments[row])
        return target in (front, back)

    def _apply_material_isolation(self):
        if not hasattr(self, "material_menu"):
            return
        context = self.action_faint_context.isChecked()
        for row, line in enumerate(self.segment_lines):
            matches = self._inspection_row_matches(row)
            line.set_visible(matches or context)
            line.set_alpha(1.0 if matches else .12)
        self._detail_dirty = True

    def _on_isolation_changed(self, *_):
        referenced_rows = set()
        if self._gap_anchor is not None:
            referenced_rows.add(self._gap_anchor["row"])
        if self._gap_result is not None:
            referenced_rows.update((self._gap_result["first_row"], self._gap_result["second_row"]))
        if self._gap_worker is not None:
            referenced_rows.update(self._gap_worker.rows)
        if any(not self._inspection_row_matches(row) for row in referenced_rows):
            self._clear_gap()
        self._refresh_segment_styles()
        self._render_normals()
        self._render_impedance_overlay()
        if self.action_fill_materials.isChecked():
            self._render_regions()
        self._detail_dirty = True
        self.canvas.draw_idle()

    def _inspection_geometry_changed(self, *_):
        self._clear_gap()
        previous = self.material_menu.value()
        self._refresh_material_choices()
        self._apply_material_isolation()
        if previous is not None:
            self._render_normals()
            self._render_impedance_overlay()
            self._schedule_regions()
        self._detail_dirty = True
        self.canvas.draw_idle()

    def _inspection_selection_changed(self):
        rows = {index.row() for index in self.table.selectedIndexes()}
        self.action_min_gap.setEnabled(len(rows) == 2 or self._gap_worker is not None)
        if self._selected_row is not None and self.detail_menu.value() is not None:
            primitives = self._segment_primitives(self.segments[self._selected_row])
            if primitives:
                x1, y1, x2, y2 = primitives[len(primitives) // 2]
                self._detail_center = ((x1 + x2) / 2, (y1 + y2) / 2)
        self._detail_dirty = True

    def _inspection_axes(self, event):
        axes = getattr(event, "inaxes", None)
        if axes is self.canvas.ax or (self._detail_ax is not None and axes is self._detail_ax):
            return axes
        return None

    def _nearest_primitive(self, event):
        axes = self._inspection_axes(event)
        if event.x is None or event.y is None or axes is None:
            return None
        best, best_distance = None, 7.0
        for row, segment in enumerate(self.segments):
            if not self._inspection_row_matches(row):
                continue
            for index, primitive in enumerate(self._segment_primitives(segment)):
                if not all(math.isfinite(value) for value in primitive):
                    continue
                start, end = axes.transData.transform([primitive[:2], primitive[2:]])
                point, distance = point_to_primitive((event.x, event.y), (*start, *end))
                if distance < best_distance:
                    best_distance = distance
                    best = dict(row=row, primitive=index,
                                point=tuple(axes.transData.inverted().transform(point)),
                                coordinates=primitive)
        return best

    def _on_measure_gap_toggled(self, checked):
        if checked and self._gap_worker is not None:
            self._clear_gap()
        if checked and self.toolbar.mode:
            if "pan" in str(self.toolbar.mode).lower():
                self.toolbar.pan()
            else:
                self.toolbar.zoom()
        self._gap_anchor = None
        if checked:
            self._show_gap("Click the first boundary, then the second. Esc ends the measurement.")
        else:
            self._update_gap_label()
        self._render_gap()
        self._detail_dirty = True
        self.canvas.draw_idle()

    def _inspection_key_press(self, event):
        if getattr(event, "key", None) == "escape":
            self.action_measure_gap.setChecked(False)

    def _inspection_button_press(self, event):
        if self.toolbar.mode or event.inaxes not in (self.canvas.ax, self._detail_ax) or event.inaxes is None:
            return False
        if event.button != 1:
            return False
        if self.action_measure_gap.isChecked():
            hit = self._nearest_primitive(event)
            if hit is None:
                self._show_gap("No boundary there. Click closer to one.")
                return True
            if self._gap_anchor is None:
                self._gap_anchor = hit
                self._gap_result = None
                self._show_gap(f"From {self.segments[hit['row']].name}. Click the second boundary.")
                self._detail_center = hit["point"]
            else:
                first = self._gap_anchor
                if (first["row"], first["primitive"]) == (hit["row"], hit["primitive"]):
                    self._show_gap("That is the same line. Click another one.")
                    return True
                second, distance = point_to_primitive(first["point"], hit["coordinates"])
                self._gap_result = dict(first_point=first["point"], second_point=second, distance=distance,
                                        first_row=first["row"], second_row=hit["row"],
                                        first_primitive=first["primitive"], second_primitive=hit["primitive"],
                                        kind="Gap")
                self._gap_anchor = None
                self._detail_center = tuple((a + b) / 2 for a, b in zip(first["point"], second))
                self._update_gap_label()
            self._render_gap()
            self._detail_dirty = True
            self.canvas.draw_idle()
            return True
        if event.inaxes is self._detail_ax:
            hit = self._nearest_primitive(event)
            if hit is not None:
                # Keep the current inset center when selecting inside the inset.
                center = self._detail_center
                self.table.selectRow(hit["row"])
                self._apply_selection(hit["row"])
                self._detail_center = center
                self._detail_dirty = True
            return True
        if self.detail_menu.value() is not None and event.xdata is not None and event.ydata is not None:
            self._detail_center = (event.xdata, event.ydata)
            self._detail_dirty = True
            self.canvas.draw_idle()
        return False

    def _measure_selected_gap(self):
        if self._gap_worker is not None:
            self._clear_gap()
            self._show_gap("Canceling\u2026")
            return
        rows = sorted({index.row() for index in self.table.selectedIndexes()})
        if len(rows) != 2:
            return
        self.action_measure_gap.setChecked(False)
        self._clear_gap()
        selected = [self.segments[row] for row in rows]
        pair_count = (len(selected[0].x) // 2) * (len(selected[1].x) // 2)
        if pair_count > 25000:
            worker = _GapWorker(self._gap_version, rows, copy.deepcopy(selected))
            self._gap_worker = worker
            worker.ready.connect(self._minimum_gap_ready)
            worker.failed.connect(self._minimum_gap_failed)
            worker.finished.connect(self._minimum_gap_finished)
            worker.finished.connect(worker.deleteLater)
            self.destroyed.connect(worker.abort.set)
            self.action_min_gap.setText("Cancel the search for the smallest gap")
            self.action_min_gap.setEnabled(True)
            self._show_gap("Looking for the smallest gap\u2026")
            worker.start()
            return
        try:
            result = closest_segment_points(*selected)
        except ValueError as exc:
            self._show_gap(str(exc))
            return
        self._minimum_gap_ready(self._gap_version, (rows, result))

    def _minimum_gap_finished(self):
        self._gap_worker = None
        self.action_min_gap.setText(self._MIN_GAP)
        self.action_min_gap.setEnabled(len({i.row() for i in self.table.selectedIndexes()}) == 2)

    def _minimum_gap_failed(self, version, message):
        if version == self._gap_version:
            self._show_gap(message)

    def _minimum_gap_ready(self, version, payload):
        if version != self._gap_version:
            return
        rows, result = payload
        if result is None:
            self._show_gap("Both segments need complete coordinates.")
            return
        if not all(self._inspection_row_matches(row) for row in rows):
            self.material_menu.choose(None)
        self._gap_anchor = None
        self._gap_result = dict(result, first_row=rows[0], second_row=rows[1], kind="Smallest gap")
        self._detail_center = tuple((a + b) / 2 for a, b in zip(result["first_point"], result["second_point"]))
        self._update_gap_label()
        self._render_gap()
        self._detail_dirty = True
        self.canvas.draw_idle()

    def _update_gap_label(self):
        result = self._gap_result
        if result is None:
            self._show_gap("")
            return
        first, second = result["first_point"], result["second_point"]
        names = f"{self.segments[result['first_row']].name} / {self.segments[result['second_row']].name}"
        unit = self._geometry_unit_label()
        message = (f"{result['kind']}: {result['distance']:.8g} {unit}  |  "
                   f"dX={second[0]-first[0]:.6g}, dY={second[1]-first[1]:.6g} {unit}  |  {names}")
        if result["distance"] == 0:
            message += "  |  they touch or cross"
        self._show_gap(message)

    def _show_gap(self, message):
        self.lbl_gap.setText(message)
        self.lbl_gap.setVisible(bool(message))

    @staticmethod
    def _remove_inspection_artists(artists):
        for artist in artists:
            try:
                artist.remove()
            except (ValueError, NotImplementedError):
                pass
        artists.clear()

    def _clear_gap(self, *_):
        self._gap_version += 1
        if self._gap_worker is not None:
            self._gap_worker.abort.set()
        self._gap_anchor = None
        self._gap_result = None
        self._remove_inspection_artists(self._gap_artists)
        self._update_gap_label()
        self._detail_dirty = True
        self.canvas.draw_idle()

    def _draw_gap(self, ax):
        artists = []
        points = [self._gap_anchor["point"]] if self._gap_anchor is not None else []
        if self._gap_result is not None:
            points = [self._gap_result["first_point"], self._gap_result["second_point"]]
        if not points:
            return artists
        xs, ys = zip(*points)
        line = Line2D(xs, ys, color="#dc6b00", linewidth=1.5, marker="o",
                      markersize=4, markerfacecolor="white", zorder=19)
        ax.add_line(line)
        artists.append(line)
        if self._gap_result is not None:
            midpoint = tuple((a + b) / 2 for a, b in zip(*points))
            artists.append(ax.annotate(
                f"{self._gap_result['distance']:.6g} {self._geometry_unit_label()}",
                xy=midpoint, xytext=(0, 10), textcoords="offset points", ha="center",
                fontsize=8, color="#783700", clip_on=True, zorder=20,
                bbox=dict(facecolor="white", edgecolor="#dc6b00", alpha=.95, pad=2)))
        return artists

    def _render_gap(self):
        self._remove_inspection_artists(self._gap_artists)
        self._gap_artists = self._draw_gap(self.canvas.ax)

    def _on_detail_changed(self, *_):
        self._detail_dirty = True
        self.canvas.draw_idle()

    def _remove_detail(self):
        self._remove_inspection_artists(self._detail_sources)
        if self._detail_ax is not None:
            try:
                self._detail_ax.remove()
            except (ValueError, KeyError):
                pass
        self._detail_ax = None
        self._detail_view = None

    def _inspection_before_load(self):
        self._remove_detail()
        self._clear_gap()
        self.action_measure_gap.setChecked(False)
        self._detail_center = None

    def _refresh_detail_if_needed(self):
        enabled = self.detail_menu.value() is not None and bool(self.segments)
        if not enabled:
            changed = self._detail_ax is not None
            if changed:
                self._remove_detail()
            return changed
        signature = self._preview_view_key()
        if not self._detail_dirty and self._detail_view == signature:
            return False
        self._detail_dirty = False
        self._detail_view = signature
        main = self.canvas.ax
        if self._detail_center is None:
            center = tuple(sum(limits) / 2 for limits in (main.get_xlim(), main.get_ylim()))
            candidates = []
            for row, segment in enumerate(self.segments):
                if not self._inspection_row_matches(row):
                    continue
                for primitive in self._segment_primitives(segment):
                    if all(math.isfinite(value) for value in primitive):
                        candidates.append(point_to_primitive(center, primitive))
            self._detail_center = min(candidates, key=lambda item: item[1])[0] if candidates else center
        if self._detail_ax is None:
            self._detail_ax = main.inset_axes([.60, .60, .36, .35], zorder=26)
            self._detail_ax.set_navigate(False)
        detail = self._detail_ax
        detail.clear()
        detail.set_navigate(False)
        detail.set_facecolor(main.get_facecolor())
        text = self._plot_theme["text"] if self._plot_theme else "#222222"
        grid = self._plot_theme["grid"] if self._plot_theme else "#999999"
        for spine in detail.spines.values():
            spine.set_color("#dc6b00")
            spine.set_linewidth(1.2)
        detail.tick_params(labelsize=6, colors=text, pad=1)
        detail.ticklabel_format(useOffset=False)
        detail.locator_params(axis="both", nbins=3)
        detail.grid(True, alpha=.22, color=grid)
        zoom = float(self.detail_menu.value())
        cx, cy = self._detail_center
        width = abs(main.get_xlim()[1] - main.get_xlim()[0]) * .36 / zoom
        height = abs(main.get_ylim()[1] - main.get_ylim()[0]) * .35 / zoom
        detail.set_xlim(cx - width / 2, cx + width / 2)
        detail.set_ylim(cy - height / 2, cy + height / 2)
        detail.set_aspect("equal", adjustable="box")
        detail.set_title(f"Detail {zoom:g}x ({self._geometry_unit_label()})", fontsize=8, color=text, pad=4)
        if self.action_fill_materials.isChecked():
            self._draw_region_patches(detail)
        for line in self.segment_lines:
            if line.get_visible():
                detail.add_line(Line2D(line.get_xdata(), line.get_ydata(), color=line.get_color(),
                    linewidth=min(line.get_linewidth(), 1.7), alpha=line.get_alpha(), zorder=3))
        if self.geometry_mode() == "bor":
            detail.axvline(0, color=grid, linestyle="--", linewidth=.8, zorder=2)
        if self.action_show_impedance.isChecked():
            for artist in self.impedance_artists:
                if isinstance(artist, Line2D):
                    detail.add_line(Line2D(artist.get_xdata(), artist.get_ydata(),
                        color=artist.get_color(), linewidth=2, alpha=artist.get_alpha(), zorder=8))
        self._render_normals(ax=detail)
        self._draw_gap(detail)
        self._remove_inspection_artists(self._detail_sources)
        rectangle = Rectangle((cx - width / 2, cy - height / 2), width, height,
                              facecolor="none", edgecolor="#dc6b00", linewidth=1.1, zorder=20)
        main.add_artist(rectangle)
        connector = ConnectionPatch(xyA=(cx, cy), coordsA="data", axesA=main,
                                    xyB=(0, 0), coordsB="axes fraction", axesB=detail,
                                    color="#dc6b00", linewidth=.7, alpha=.7, zorder=25)
        main.add_artist(connector)
        self._detail_sources.extend((rectangle, connector))
        return True
