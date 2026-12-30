"""Exhaustive thickness study: every layer alone and every combination."""
from __future__ import annotations

import copy
from pathlib import Path
import threading

import numpy as np
from matplotlib.figure import Figure
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QGridLayout, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QPushButton, QScrollArea, QSplitter, QTableWidget,
                               QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from .analysis_data import SweepResult
from .analysis_workflow import _file_contents
from .compute import layer_material_label
from .io import layer_config_to_dict
from .plot import style_axis, style_legend
from .plot_widgets import PlotToolbar, ScrollingCanvas
from .range_controls import RangeControls
from .thickness_envelope_plot import draw_envelopes
from .thickness_envelopes import (SETUP_DEFAULTS, case_thicknesses, envelope_workload,
                                  export_envelope_files, run_thickness_envelopes, thickness_axes,
                                  validate_setup)
from .tolerance_analysis import export_tolerance_report
from .tolerance_config import StopToleranceAnalysis
from .ui_controls import filedialog, messagebox
from .ui_options import SETUP_CHANGED

FIELDS = [[('f_start', 'Frequency start (GHz)'), ('f_stop', 'Stop'), ('f_step', 'Step')],
          [('a_start', 'Incidence from normal (°)'), ('a_stop', 'Stop'), ('a_step', 'Step')],
          [('polarization', 'Polarization'), ('target', 'Reflection Target (dB)')]]
VIEWS = ('Thickness envelopes', 'Whole-band best/worst stacks', 'Layer sensitivity')
SETUP, RESULTS, DETAILS = range(3)


def _study_layers(layers):
    """The layer fields and material files that change a thickness study."""
    return [({k: v for k, v in layer_config_to_dict(layer).items()
              if k != 'tolerances' and not k.startswith('inv_rs_')},
             [_file_contents(path) for path in (layer.file_0deg, layer.file_90deg) if path]) for layer in layers]


class ThicknessWidget(QWidget):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.result = None
        self.colors = None
        self.active = False
        self.detail_panel = None
        self._stop = threading.Event()
        self._progress = None
        self._refreshing = True
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)
        self._build_setup()
        self._build_results()
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.show_progress)
        self._refreshing = False
        self.refresh_layers()

    def _build_setup(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        scroll.setWidget(page)
        self.tabs.addTab(scroll, 'Setup')
        layout = QVBoxLayout(page)
        grid = QGridLayout()
        self.fields = {}
        for row, entries in enumerate(FIELDS):
            for col, (key, label) in enumerate(entries):
                grid.addWidget(QLabel(label), row, 2*col)
                if key == 'polarization':
                    edit = QComboBox()
                    edit.addItems(['TE', 'TM', 'Both'])
                    edit.setCurrentText(SETUP_DEFAULTS[key])
                    edit.currentTextChanged.connect(self.refresh_workload)
                else:
                    edit = QLineEdit(SETUP_DEFAULTS[key])
                    edit.textChanged.connect(self.refresh_workload)
                edit.setFixedWidth(106)
                self.fields[key] = edit
                grid.addWidget(edit, row, 2*col + 1)
        grid.setColumnStretch(6, 1)
        layout.addLayout(grid)
        self.ranges = QTableWidget(0, 6)
        self.ranges.setHorizontalHeaderLabels(['Layer', 'Vary', 'Nominal (in)', 'Minimum (in)', 'Maximum (in)', 'Step (in)'])
        self.ranges.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        for col in range(1, 6):
            self.ranges.setColumnWidth(col, 85 if col == 1 else 110)
        self.ranges.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ranges.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ranges.setSelectionMode(QAbstractItemView.SingleSelection)
        self.ranges.verticalHeader().hide()
        self.ranges.setMinimumHeight(220)
        self.ranges.itemDoubleClicked.connect(lambda _item: self.edit_selected_layer())
        layout.addWidget(self.ranges, 1)
        stack = QHBoxLayout()
        self.edit_range = QPushButton('Edit selected layer…')
        self.edit_range.clicked.connect(self.edit_selected_layer)
        self.edit_stack = QPushButton('Edit stack…')
        self.edit_stack.clicked.connect(lambda: self.host._open_guide_workflow('Impedance'))
        for button in (self.edit_range, self.edit_stack):
            stack.addWidget(button)
        stack.addStretch(1)
        layout.addLayout(stack)
        buttons = QHBoxLayout()
        self.run_button = QPushButton('Analyze every combination')
        self.run_button.clicked.connect(self.run)
        self.stop_button = QPushButton('Stop')
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop.set)
        for button in (self.run_button, self.stop_button):
            buttons.addWidget(button)
        self.workload = QLabel()
        self.workload.setWordWrap(True)
        self.progress_label = QLabel()
        buttons.addWidget(self.workload, 1)
        buttons.addWidget(self.progress_label)
        layout.addLayout(buttons)

    def _build_results(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.tabs.addTab(page, 'Results')
        self.notice = QLabel(SETUP_CHANGED)
        layout.addWidget(self.notice)
        bar = QHBoxLayout()
        self.view, self.panel_choice, self.pol_choice, self.angle_choice = (QComboBox() for _ in range(4))
        self.view.addItems(VIEWS)
        for label, choice, stretch in (('View', self.view, 0), ('', self.panel_choice, 1), ('Pol', self.pol_choice, 0),
                                       ('Incidence', self.angle_choice, 0)):
            if label:
                caption = QLabel(label)
                bar.addWidget(caption)
                if choice is not self.view:
                    choice.caption = caption
            bar.addWidget(choice, stretch)
            choice.currentIndexChanged.connect(self.draw)
        layout.addLayout(bar)
        self.figure = Figure(figsize=(9, 4), dpi=100, layout='constrained')
        self.canvas = ScrollingCanvas(self.figure)
        self.canvas.mpl_connect('button_press_event', self.inspect_point)
        toolbar = PlotToolbar(self.canvas, self)
        toolbar.add_command('Save plot…', self.host._save_plot)
        self.csv_action = toolbar.add_command('Export envelope CSV…', self.export_csv)
        self.export_action = toolbar.add_command('Export study JSON…', self.export)
        layout.addWidget(toolbar)
        plots = QScrollArea()
        plots.setWidgetResizable(True)
        plots.setWidget(self.canvas)
        self.summary = QTableWidget(0, 7)
        self.summary.setHorizontalHeaderLabels(['Study', 'Best peak (dB)', 'Worst peak (dB)', 'Worst margin (dB)',
                                                'Passing', 'Best stack (in)', 'Worst stack (in)'])
        header = self.summary.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        for col in range(1, 5):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.summary.setWordWrap(False)
        self.summary.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.summary.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.summary.setSelectionMode(QAbstractItemView.SingleSelection)
        self.summary.verticalHeader().hide()
        self.summary.verticalHeader().setDefaultSectionSize(25)
        self.summary.itemSelectionChanged.connect(self.select_summary)
        self.split = QSplitter(Qt.Vertical)
        self.split.addWidget(plots)
        self.split.addWidget(self.summary)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 0)
        layout.addWidget(self.split, 1)
        self.point_details = QLabel()
        self.point_details.setWordWrap(True)
        self.point_details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.point_details.hide()
        layout.addWidget(self.point_details)
        self.tabs.setTabEnabled(RESULTS, False)

    def attach_layer_details(self, panel):
        self.detail_panel = panel
        page = QWidget()
        layout = QVBoxLayout(page)
        bar = QHBoxLayout()
        self.detail_layer = QComboBox()
        self.detail_angle = QComboBox()
        bar.addWidget(QLabel('Layer'))
        bar.addWidget(self.detail_layer, 1)
        bar.addWidget(QLabel('Incidence'))
        bar.addWidget(self.detail_angle)
        layout.addLayout(bar)
        layout.addWidget(panel, 1)
        panel.show()  # Reparenting a hidden stacked page retains its hidden flag.
        self.tabs.addTab(page, 'Layer details')
        self.detail_layer.currentIndexChanged.connect(self.show_layer_details)
        self.detail_angle.currentIndexChanged.connect(self.show_layer_details)
        self.tabs.setTabEnabled(DETAILS, False)

    def capture_setup(self):
        return {key: edit.currentText() if isinstance(edit, QComboBox) else edit.text()
                for key, edit in self.fields.items()}

    def restore_setup(self, setup):
        self._refreshing = True
        try:
            for key, edit in self.fields.items():
                edit.setCurrentText(setup[key]) if isinstance(edit, QComboBox) else edit.setText(setup[key])
        finally:
            self._refreshing = False
        self.clear_result()
        self.refresh_layers()

    def refresh_layers(self):
        self._refreshing = True
        try:
            for controls in getattr(self, 'range_controls', []):
                controls.deleteLater()
            self.range_controls = []
            self.ranges.setRowCount(0)
            for index, layer in enumerate(self.host.layers):
                if layer.is_sheet:
                    continue
                row = self.ranges.rowCount()
                self.ranges.insertRow(row)
                item = QTableWidgetItem(f'{index+1}. {layer_material_label(layer)}')
                item.setData(Qt.UserRole, index)
                self.ranges.setItem(row, 0, item)
                self.ranges.setItem(row, 2, QTableWidgetItem(f'{layer.thickness_in:.12g}'))
                controls = RangeControls(self, (layer.inv_t_min_in, layer.inv_t_max_in, layer.inv_t_accuracy_in))
                self.range_controls.append(controls)
                cell = QWidget()  # keeps the checkbox readable in the selected row
                cell_layout = QHBoxLayout(cell)
                cell_layout.setContentsMargins(4, 0, 0, 0)
                cell_layout.addWidget(controls.toggle)
                self.ranges.setCellWidget(row, 1, cell)
                for col, edit in zip((3, 4, 5), controls.fields):
                    self.ranges.setCellWidget(row, col, edit)
                    edit.textChanged.connect(self.refresh_workload)
                    edit.editingFinished.connect(self.commit_if_valid)
                controls.toggle.toggled.connect(self.range_toggled)
            if self.ranges.rowCount():
                self.ranges.selectRow(0)
        finally:
            self._refreshing = False
        self.refresh_workload()

    def range_toggled(self, *_):
        self.commit_if_valid()
        self.refresh_workload()

    def range_snapshot(self):
        layers = copy.deepcopy(self.host.layers)
        for row, controls in enumerate(self.range_controls):
            index = self.ranges.item(row, 0).data(Qt.UserRole)
            layer = layers[index]
            if controls.toggle.isChecked():
                low, high, step = (edit.text().strip() for edit in controls.fields)
                try:
                    layer.inv_t_min_in, layer.inv_t_max_in = float(low), float(high)
                    layer.inv_t_accuracy_in = float(step) if step else None
                except ValueError:
                    raise ValueError(f'Layer {index+1}: enter numeric minimum, maximum and step.') from None
            else:
                layer.inv_t_min_in = layer.inv_t_max_in = layer.inv_t_accuracy_in = None
            thickness_axes([layer])
        return layers

    def commit_ranges(self):
        """Store the ranges in the stack, which Inverse Design shares."""
        for old, new in zip(self.host.layers, self.range_snapshot()):
            old.inv_t_min_in, old.inv_t_max_in, old.inv_t_accuracy_in = new.inv_t_min_in, new.inv_t_max_in, new.inv_t_accuracy_in
        self.host._schedule_inverse_work_count()

    def commit_if_valid(self):
        if self._refreshing or self.host.job_is_running():
            return
        try:
            self.commit_ranges()
        except ValueError:
            pass  # The unfinished edit shows beside Run; Run and Save reject it.

    def edit_selected_layer(self):
        item = self.ranges.item(self.ranges.currentRow(), 0)
        if item is None or self.host.job_is_running():
            return
        self.host.layer_list.setCurrentRow(item.data(Qt.UserRole))
        self.host._edit_layer()

    def refresh_workload(self, *_):
        if self._refreshing:
            return
        try:
            work = envelope_workload(self.range_snapshot(), self.capture_setup(), retain_layer_metrics=True)
            self.workload.setText(f'{work["joint_combinations"]:,} combinations')
        except ValueError as exc:
            self.workload.setText(str(exc))
        self.notice.setVisible(self.result is not None and self.changed_since_run())

    def changed_since_run(self):
        try:
            return (validate_setup(self.capture_setup()) != self.result['setup']
                    or _study_layers(self.range_snapshot()) != self._run_layers)
        except ValueError:
            return True

    def set_busy(self, busy):
        for widget in (self.edit_range, self.edit_stack, self.run_button, self.ranges, *self.fields.values()):
            widget.setEnabled(not busy)
        self.stop_button.setEnabled(busy and self.active)
        for action in (self.export_action, self.csv_action):
            action.setEnabled(not busy and self.result is not None)
        if not busy:
            self.timer.stop()
            self.active = False
            self.progress_label.clear()
            self.refresh_workload()

    def show_progress(self):
        if self._progress:
            done, total, phase = self._progress
            text = f'{done:,} / {total:,} · {phase}'
            self.progress_label.setText(text)
            self.host.status_var.set('Thickness: ' + text)
            self.host.status_progress.setRange(0, 1000)
            self.host.status_progress.setValue(int(1000 * done / max(total, 1)))

    def run(self):
        if self.host.job_is_running():
            return
        try:
            self.commit_ranges()
            setup = validate_setup(self.capture_setup())
            snapshot = self.host._snapshot_layers()
            envelope_workload(snapshot, setup, retain_layer_metrics=True)
            run_layers = _study_layers(snapshot)
        except ValueError as exc:
            messagebox.showerror('Thickness setup', str(exc))
            return
        self._stop.clear()
        self._progress = None
        self.active = True
        self.timer.start()

        def progress(*step):
            self._progress = step

        def worker():
            try:
                return run_thickness_envelopes(self.host._load_layers(snapshot), snapshot, setup,
                                               stop_requested=self._stop.is_set, progress=progress,
                                               retain_layer_metrics=True)
            except StopToleranceAnalysis:
                raise StopToleranceAnalysis('Thickness study stopped; previous results retained.') from None

        def success(result):
            self.result, self._run_layers = result, run_layers
            self.publish()
            self.tabs.setCurrentIndex(RESULTS)
        self.host._run_background_task('Thickness', worker, success, 'Thickness error')

    def clear_result(self):
        self.result = None
        self.summary.setRowCount(0)
        self.notice.hide()
        self.tabs.setCurrentIndex(SETUP)
        self.tabs.setTabEnabled(RESULTS, False)
        for action in (self.export_action, self.csv_action):
            action.setEnabled(False)
        if self.detail_panel is not None:
            self.tabs.setTabEnabled(DETAILS, False)
            self.detail_panel.result = None
            self.detail_panel.draw()
        self.draw()

    def publish(self):
        r = self.result
        choices = (self.panel_choice, self.pol_choice, self.angle_choice)
        texts = (['All plots'] + [p['label'] for p in r['panels']], [p.upper() for p in r['polarizations']],
                 ['All selected angles'] + [f'{a:g}°' for a in r['angles_deg']])
        for choice, items in zip(choices, texts):
            choice.blockSignals(True)
            choice.clear()
            choice.addItems(items)
        self.angle_choice.setCurrentIndex(1)
        for choice in choices:
            choice.blockSignals(False)
        self.notice.hide()
        for action in (self.export_action, self.csv_action):
            action.setEnabled(not self.host.job_is_running())

        def stack(record):
            return ' / '.join(f'{t:.6g}' for t, layer in zip(record['thicknesses_in'], r['layers'])
                              if not layer.get('is_sheet', False))

        def limit(record):
            point = record['limiting_point']
            return (f'{record["worst_reflection_db"]:.6g} dB at {point["frequency_ghz"]:g} GHz, '
                    f'{point["angle_deg"]:g}°, {point["polarization"].upper()}')
        self.summary.blockSignals(True)
        self.summary.setRowCount(len(r['panels']))
        for row, p in enumerate(r['panels']):
            best, worst = p['best_stack'], p['worst_stack']
            values = [(p['label'], p['label']), (f'{best["worst_reflection_db"]:.6g}', limit(best)),
                      (f'{worst["worst_reflection_db"]:.6g}', limit(worst)), (f'{worst["margin_db"]:.6g}', limit(worst)),
                      (f'{p["passing_cases"]:,} / {p["cases"]:,}', ''), (stack(best),)*2, (stack(worst),)*2]
            for col, (text, hover) in enumerate(values):
                item = QTableWidgetItem(text)
                item.setToolTip(hover)
                self.summary.setItem(row, col, item)
        self.summary.clearSelection()
        self.summary.setCurrentItem(None)
        self.summary.blockSignals(False)
        table = min(len(r['panels']), 6)*25 + 32
        self.split.setSizes([max(200, self.split.height() - table), table])
        self.tabs.setTabEnabled(RESULTS, True)
        if self.detail_panel is not None:
            panel = self.detail_panel
            panel.target.blockSignals(True)
            panel.target.setValue(r['target_db'])
            panel.target.blockSignals(False)
            for choice, items in ((self.detail_layer, texts[0][1:-1]), (self.detail_angle, texts[2][1:])):
                choice.blockSignals(True)
                choice.clear()
                choice.addItems(items)
                choice.blockSignals(False)
            self.tabs.setTabEnabled(DETAILS, True)
            self.show_layer_details()
        self.draw()

    def show_layer_details(self, *_):
        if self.result is None:
            return
        r = self.result
        p = r['panels'][max(0, self.detail_layer.currentIndex())]
        ai = max(0, self.detail_angle.currentIndex())
        metrics = {pol.upper(): {k: v[:, pi, ai, :].T for k, v in p['metrics'].items()}
                   for pi, pol in enumerate(r['polarizations'])}
        self.detail_panel.set_result(SweepResult(
            list(r['frequencies_ghz']), list(p['thickness_values_in']), 'Thickness (in)',
            f'{p["label"]} · {r["angles_deg"][ai]:g}° incidence · other layers nominal', metrics,
            polarization=r['polarizations'][0].upper(), summary=r['interpretation']))

    def select_summary(self):
        self.panel_choice.setCurrentIndex(self.summary.currentRow() + 1)

    def apply_theme(self, colors):
        self.colors = colors
        self.draw()

    def draw(self, *_):
        self.point_details.hide()
        view = self.view.currentText()
        for choice in (self.panel_choice, self.pol_choice, self.angle_choice):
            for widget in (choice, getattr(choice, 'caption', None)):
                if widget is not None:
                    widget.setVisible(view != 'Layer sensitivity')
        self.figure.clear()
        self.canvas.setMinimumHeight(200)
        if self.colors:
            self.figure.set_facecolor(self.colors['plot_bg'])
        if self.result is not None:
            if view == 'Thickness envelopes':
                rows = draw_envelopes(self.figure, self.result, max(0, self.panel_choice.currentIndex()),
                                      self.pol_choice.currentIndex(), self.angle_choice.currentIndex(), self.colors)
                self.canvas.setMinimumHeight(max(200, 190*rows))
            else:
                self.draw_ranking(view)
        self.canvas.draw_idle()

    def draw_ranking(self, view):
        r = self.result
        ax = self.figure.add_subplot(111)
        if self.colors:
            style_axis(ax, self.colors)
        if view == 'Layer sensitivity':
            panels = sorted(r['panels'][:-1], key=lambda p: p['margin_loss_db'])
            ax.barh([p['label'] for p in panels], [p['margin_loss_db'] for p in panels], color='#529ce8')
            ax.set_xlabel('Largest whole-band margin loss versus nominal (dB)')
            return
        p = r['panels'][self.panel_choice.currentIndex() - 1]  # 'All plots' shows the combined study
        pi = max(0, self.pol_choice.currentIndex())
        ai = self.angle_choice.currentIndex() - 1
        for key, color, label in (('best_stack', '#59c6a1', 'Best stack'), ('worst_stack', '#f4ad61', 'Worst stack')):
            grid = p[key]['reflection_db'][pi]
            ax.plot(r['frequencies_ghz'], grid.max(axis=0) if ai < 0 else grid[ai], '.-', color=color, label=label)
        ax.axhline(r['target_db'], linestyle=':', color='#999999', label='Reflection Target')
        ax.set(xlabel='Frequency (GHz)', ylabel='PEC reflection (dB)',
               title=f'{p["label"]} · {self.pol_choice.currentText()} · {self.angle_choice.currentText()}')
        ax.grid(alpha=.2)
        style_legend(ax.legend(fontsize=8), self.colors)

    def inspect_point(self, event):
        """Show the stacks behind both bounds at the clicked frequency."""
        if self.result is None or self.view.currentText() != 'Thickness envelopes' or event.inaxes not in self.figure.axes:
            return
        r = self.result
        selected = self.panel_choice.currentIndex()
        p = r['panels'][selected - 1 if selected else self.figure.axes.index(event.inaxes)]
        pi = max(0, self.pol_choice.currentIndex())
        fi = int(np.argmin(np.abs(np.asarray(r['frequencies_ghz']) - event.xdata)))
        parts = []
        for key, label, pick in (('min', 'Minimum', np.argmin), ('max', 'Maximum', np.argmax)):
            ai = self.angle_choice.currentIndex() - 1
            if ai < 0:
                ai = int(pick(p[key + '_db'][pi, :, fi]))
            values = case_thicknesses(r, p, int(p[key + '_case_index'][pi, ai, fi]))
            stack = ', '.join(f'L{i+1}: {t:.12g} in' for i, t in enumerate(values)
                              if not r['layers'][i].get('is_sheet', False))
            parts.append(f'{label} {p[key + "_db"][pi, ai, fi]:.6g} dB at {r["angles_deg"][ai]:g}°: {stack}')
        self.point_details.setText(f'{p["label"]} · {r["frequencies_ghz"][fi]:g} GHz · {r["polarizations"][pi].upper()}\n'
                                   + '\n'.join(parts))
        self.point_details.show()

    def export(self):
        if self.result is None or self.host.job_is_running():
            return
        result = self.result
        path = filedialog.asksaveasfilename(title='Export Thickness study', defaultextension='.json',
                                            filetypes=[('JSON report', '*.json')])
        if path:
            self.host._run_background_task('Export Thickness study', lambda: export_tolerance_report(Path(path), result),
                                           lambda _: self.host.status_var.set(f'Saved Thickness study: {path}'), 'Export error')

    def export_csv(self):
        if self.result is None or self.host.job_is_running():
            return
        from .export_paths import polarization_paths
        result = self.result
        path = filedialog.asksaveasfilename(title='Export thickness envelope curves', defaultextension='.csv',
                                            filetypes=[('CSV', '*.csv')])
        if not path:
            return
        paths = list(polarization_paths(path, result['polarizations']).values())
        if self.host._confirm_output_replacements(paths, operation='Thickness envelope export'):
            self.host._run_background_task(
                'Export thickness envelopes', lambda: export_envelope_files(path, result),
                lambda files: self.host.status_var.set('Exported: ' + ', '.join(str(p) for p in files)), 'Envelope export error')
