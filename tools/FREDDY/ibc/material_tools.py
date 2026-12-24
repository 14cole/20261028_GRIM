"""Material data tools: causality check, Debye/Lorentz fit, S-parameter extraction."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QSplitter, QTabWidget, QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

from .compute import MaterialTable, make_frequency_sweep
from .converter_dialog import _ConversionThread
from .io import read_material_table, write_material_table
from .material_dispersion import (
    DEBYE, EPSILON, LORENTZ, MAX_TERMS, MIXED, MU, check_causality, fit_dispersion, fitted_table,
)
from .plot import style_axis
from .s_parameters import SampleSetup, extract, read_s_parameters

LENGTHS = {'mm': 1e-3, 'in': 0.0254}
MODELS = (('Debye and Lorentz', MIXED), ('Debye only', DEBYE), ('Lorentz only', LORENTZ))
PANELS = (('ε real', 'eps_r', 'real'), ('ε imaginary', 'eps_r', 'imag'),
          ('μ real', 'mu_r', 'real'), ('μ imaginary', 'mu_r', 'imag'))


@dataclass
class _Source:
    label: str
    table: MaterialTable
    note: str = ''


def _spin(low, high, value, decimals, tip=''):
    box = QDoubleSpinBox()
    box.setDecimals(decimals)
    box.setRange(low, high)
    box.setValue(value)
    box.setToolTip(tip)
    return box


class MaterialToolsDialog(QDialog):
    """Calculations run off the UI thread. Files are written only on request."""

    def __init__(self, parent=None, sources=(), colors=None, on_saved=None):
        super().__init__(parent)
        self.setWindowTitle('Material Data Tools')
        self.resize(1180, 780)
        self.colors = colors or {}
        self.on_saved = on_saved
        self.job = None
        self.sources = []
        self.checks = self.fits = self.extraction = self.s_parameters = None
        layout = QVBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter, 1)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_fit_page(), 'Check and fit ε/μ')
        self.tabs.addTab(self._build_extract_page(), 'S-parameters to ε/μ')
        self.tabs.currentChanged.connect(lambda _index: self.refresh())
        splitter.addWidget(self.tabs)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.figure = Figure(figsize=(7, 5), dpi=100, constrained_layout=True)
        self.axes = self.figure.subplots(2, 2, sharex=True).ravel()
        self.canvas = FigureCanvas(self.figure)
        right_layout.addWidget(NavigationToolbar(self.canvas, right))
        right_layout.addWidget(self.canvas, 3)
        self.report = QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setMinimumHeight(170)
        right_layout.addWidget(self.report, 1)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([390, 790])
        footer = QHBoxLayout()
        self.status = QLabel('')
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        footer.addWidget(self.status, 1)
        self.close_button = QPushButton('Close')
        self.close_button.clicked.connect(self.reject)
        footer.addWidget(self.close_button)
        layout.addLayout(footer)
        for label, table in sources:
            self._add_source(label, table)
        self.source_box.setCurrentIndex(0 if self.sources else -1)
        self.source_box.currentIndexChanged.connect(lambda _index: self._source_changed())
        self._source_changed()

    # --- Pages ---------------------------------------------------------------

    def _build_fit_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        intro = QLabel('The check compares ε′ and μ′ with the values that the loss allows in a passive, causal '
                       'material. A fit replaces the data with a smooth model that always obeys that rule.')
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.source_box = QComboBox()
        self.source_box.setMinimumWidth(200)
        layout.addWidget(QLabel('Material'))
        layout.addWidget(self.source_box)
        self.open_material_button = QPushButton('Open material CSV…')
        self.open_material_button.clicked.connect(self._open_material)
        layout.addWidget(self.open_material_button)
        form = QFormLayout()
        self.model_box = QComboBox()
        for label, key in MODELS:
            self.model_box.addItem(label, key)
        self.model_box.setToolTip('Debye terms describe relaxation: loss peaks broadly and ε′ falls. Lorentz terms '
                                  'describe resonance: ε′ rises, then drops across a narrower loss peak.')
        form.addRow('Fit model', self.model_box)
        self.count_box = QSpinBox()
        self.count_box.setRange(-1, MAX_TERMS)
        self.count_box.setValue(-1)
        self.count_box.setSpecialValueText('Automatic')
        self.count_box.setToolTip('Automatic adds terms until the error target is met or more terms stop helping.')
        form.addRow('Terms for each of ε and μ', self.count_box)
        self.target_box = _spin(0.01, 50, 1.0, 2, 'Relative rms error at which Automatic stops adding terms.')
        self.target_box.setSuffix(' %')
        form.addRow('Fit error target', self.target_box)
        self.conduction_box = QCheckBox('Include conductivity (1/f loss in ε)')
        form.addRow(self.conduction_box)
        layout.addLayout(form)
        self.fit_button = QPushButton('Fit')
        self.fit_button.clicked.connect(self._fit)
        layout.addWidget(self.fit_button)
        save = QFormLayout()
        self.grid_box = QComboBox()
        self.grid_box.addItems(('Data frequencies', 'Start, stop, step'))
        self.grid_box.currentIndexChanged.connect(self._sync)
        save.addRow('Save fit at', self.grid_box)
        self.grid_spins = [_spin(1e-6, 1e6, value, 6) for value in (1.0, 18.0, 0.1)]
        for label, box in zip(('Start (GHz)', 'Stop (GHz)', 'Step (GHz)'), self.grid_spins):
            save.addRow(label, box)
        layout.addLayout(save)
        self.save_fit_button = QPushButton('Save fit as material CSV…')
        self.save_fit_button.clicked.connect(self._save_fit)
        layout.addWidget(self.save_fit_button)
        layout.addStretch(1)
        return page

    def _build_extract_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        intro = QLabel('Extract ε and μ of a flat sample from a two-port measurement. Open a Touchstone .s2p file, '
                       'or a CSV with s11 and s21 columns.')
        intro.setWordWrap(True)
        layout.addWidget(intro)
        row = QHBoxLayout()
        self.s_path = QLineEdit()
        self.s_path.setReadOnly(True)
        row.addWidget(self.s_path, 1)
        self.open_s_button = QPushButton('Open…')
        self.open_s_button.clicked.connect(self._open_s_parameters)
        row.addWidget(self.open_s_button)
        layout.addLayout(row)
        form = QFormLayout()
        self.unit_box = QComboBox()
        self.unit_box.addItems(LENGTHS)
        form.addRow('Length unit', self.unit_box)
        self.thickness_box = _spin(0, 1e4, 0.0, 5, 'A 1% thickness error changes ε·μ by about 2%.')
        form.addRow('Sample thickness', self.thickness_box)
        tip = 'Empty length between the calibrated reference plane and the sample face.'
        self.gap1_box, self.gap2_box = _spin(0, 1e5, 0.0, 5, tip), _spin(0, 1e5, 0.0, 5, tip)
        form.addRow('Port 1 to sample', self.gap1_box)
        form.addRow('Sample to port 2', self.gap2_box)
        self.cutoff_box = _spin(0, 1e4, 0.0, 5, 'TE10 cutoff in GHz: 149.896 ÷ guide width in mm. WR-90: 6.557.')
        self.cutoff_box.setSpecialValueText('None (free space or coax)')
        form.addRow('Waveguide cutoff (GHz)', self.cutoff_box)
        self.method_box = QComboBox()
        self.method_box.addItems(('ε and μ (Nicolson-Ross-Weir)', 'ε only, with μ = 1'))
        self.method_box.setToolTip('For a nonmagnetic sample, μ = 1 is far more accurate near a half wave.')
        form.addRow('Extract', self.method_box)
        self.branch_box = QSpinBox()
        self.branch_box.setRange(-1, 200)
        self.branch_box.setValue(-1)
        self.branch_box.setSpecialValueText('Automatic')
        self.branch_box.setToolTip('Whole turns added to the phase through a thick sample. Automatic compares '
                                   'phase delay with group delay.')
        form.addRow('Phase branch', self.branch_box)
        self.average_box = QCheckBox('Average both directions (S22 and S12)')
        self.average_box.setChecked(True)
        form.addRow(self.average_box)
        self.conjugate_box = QCheckBox('File uses e^(−iωt), as some simulators do')
        form.addRow(self.conjugate_box)
        self.s_error_box = _spin(0, 1, 0.01, 4, 'Assumed error in S11 and S21, used for the shaded range.')
        form.addRow('S-parameter error', self.s_error_box)
        layout.addLayout(form)
        self.extract_button = QPushButton('Extract')
        self.extract_button.clicked.connect(self._extract)
        layout.addWidget(self.extract_button)
        limit = QFormLayout()
        self.limit_box = _spin(0, 1000, 0.0, 1, 'Rows with a larger estimated error are left out of saved data. '
                                               'FREDDY then interpolates across the gap.')
        self.limit_box.setSuffix(' %')
        self.limit_box.setSpecialValueText('Keep all rows')
        limit.addRow('Leave out rows above', self.limit_box)
        layout.addLayout(limit)
        self.use_button = QPushButton('Check and fit this result')
        self.use_button.clicked.connect(self._use_extraction)
        layout.addWidget(self.use_button)
        self.save_extract_button = QPushButton('Save as material CSV…')
        self.save_extract_button.clicked.connect(self._save_extraction)
        layout.addWidget(self.save_extract_button)
        layout.addStretch(1)
        for box in (self.thickness_box, self.gap1_box, self.gap2_box, self.cutoff_box, self.s_error_box,
                    self.branch_box):
            box.valueChanged.connect(self._discard_extraction)
        for box in (self.unit_box, self.method_box):
            box.currentIndexChanged.connect(self._discard_extraction)
        for box in (self.average_box, self.conjugate_box):
            box.toggled.connect(self._discard_extraction)
        return page

    # --- Material sources ----------------------------------------------------

    def _add_source(self, label, table, note=''):
        self.sources.append(_Source(label, table, note))
        self.source_box.addItem(label)

    def _source(self):
        index = self.source_box.currentIndex()
        return self.sources[index] if 0 <= index < len(self.sources) else None

    def _source_changed(self):
        self.checks = self.fits = None
        source = self._source()
        if source is not None:
            f = source.table.freq_ghz
            for box, value in zip(self.grid_spins, (f[0], f[-1], (f[-1] - f[0])/200 or 0.1)):
                box.setValue(value)
            table = source.table
            self._run(lambda: _check(table), self._checked, 'Checking…')
        else:
            self.refresh()

    def _checked(self, result):
        self.checks = result
        self.refresh()

    def _open_material(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Open material CSV', '', 'Material CSV (*.csv)')
        if path:
            self.load_material(path)

    def load_material(self, path):
        try:
            table = read_material_table(Path(path))
        except Exception as exc:
            self._show_error(exc)
            return
        self._add_source(Path(path).name, table)
        self._select_newest()

    def _select_newest(self):
        self.tabs.setCurrentIndex(0)
        last = len(self.sources) - 1
        if self.source_box.currentIndex() == last:
            self._source_changed()
        else:
            self.source_box.setCurrentIndex(last)

    # --- Fit -----------------------------------------------------------------

    def _fit(self):
        source = self._source()
        if source is None:
            return
        count = self.count_box.value()
        options = dict(kind=self.model_box.currentData(), count=None if count < 0 else count,
                       tolerance=self.target_box.value()/100)
        conduction, table = self.conduction_box.isChecked(), source.table

        def work():
            return (fit_dispersion(table.freq_ghz, table.eps_r, EPSILON, conduction=conduction, **options),
                    fit_dispersion(table.freq_ghz, table.mu_r, MU, **options))

        def finished(result):
            self.fits = result
            self.refresh()
        self._run(work, finished, 'Fitting…')

    def _save_fit(self):
        source = self._source()
        try:
            if self.grid_box.currentIndex() == 0:
                f = source.table.freq_ghz
            else:
                f = make_frequency_sweep(*(box.value() for box in self.grid_spins))
            table = fitted_table(*self.fits, f)
        except Exception as exc:
            self._show_error(exc)
            return
        low, high = source.table.freq_ghz[0], source.table.freq_ghz[-1]
        note = ''
        if f[0] < low*(1 - 1e-9) or f[-1] > high*(1 + 1e-9):
            note = f' It extends beyond the data ({low:g}–{high:g} GHz), where the model is only a guess.'
        self._save(table, f'{Path(source.label).stem}_fit.csv', note)

    # --- S-parameters --------------------------------------------------------

    def _open_s_parameters(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Open S-parameters', '',
                                              'S-parameters (*.s2p *.ts *.csv *.txt);;All files (*)')
        if path:
            self.load_s_parameters(path)

    def load_s_parameters(self, path):
        self.extraction = None
        try:
            self.s_parameters = read_s_parameters(path)
        except Exception as exc:
            self.s_parameters = None
            self.s_path.clear()
            self.refresh()
            self._show_error(exc)
            return
        self.s_path.setText(str(path))
        self.tabs.setCurrentIndex(1)
        self.refresh()
        f = self.s_parameters.freq_ghz
        self.status.setText(f'{f.size} rows, {f[0]:g}–{f[-1]:g} GHz. Enter the sample thickness, then Extract.')

    def sample_setup(self):
        unit = LENGTHS[self.unit_box.currentText()]
        branch = self.branch_box.value()
        return SampleSetup(
            self.thickness_box.value()*unit, self.gap1_box.value()*unit, self.gap2_box.value()*unit,
            self.cutoff_box.value(), self.method_box.currentIndex() == 1, None if branch < 0 else branch,
            self.conjugate_box.isChecked(), self.average_box.isChecked(), self.s_error_box.value())

    def _extract(self):
        try:
            setup, data = self.sample_setup(), self.s_parameters
        except Exception as exc:
            self._show_error(exc)
            return

        def finished(result):
            self.extraction = result
            self.refresh()
        self._run(lambda: extract(data, setup), finished, 'Extracting…')

    def _discard_extraction(self, *_args):
        if self.extraction is not None:
            self.extraction = None
            self.refresh()
            self.status.setText('Settings changed. Extract again.')

    def _extracted_table(self):
        limit = self.limit_box.value()
        return self.extraction.table(limit/100 if limit > 0 else None)

    def _use_extraction(self):
        try:
            table, note = self._extracted_table()
        except Exception as exc:
            self._show_error(exc)
            return
        self._add_source(f'{Path(self.s_path.text()).stem} (extracted)', table, note)
        self._select_newest()

    def _save_extraction(self):
        try:
            table, note = self._extracted_table()
        except Exception as exc:
            self._show_error(exc)
            return
        self._save(table, f'{Path(self.s_path.text()).stem}_material.csv', ' ' + note)

    # --- Shared --------------------------------------------------------------

    def _save(self, table, name, note):
        path, _ = QFileDialog.getSaveFileName(self, 'Save material CSV', name, 'Material CSV (*.csv)')
        if not path:
            return
        path = Path(path)
        if not path.suffix:
            path = path.with_suffix('.csv')
        try:
            write_material_table(path, table)
        except Exception as exc:
            self._show_error(exc)
            return
        self.status.setText(f'Saved {len(table.freq_ghz):,} rows to {path}.{note}')
        if self.on_saved is not None:
            self.on_saved(path)

    def _show_error(self, exc):
        self.status.setText(str(exc))
        QMessageBox.warning(self, 'Material Data Tools', str(exc))

    def _run(self, work, finished, message):
        if self.job is not None:
            return
        self.job, self._when_finished = _ConversionThread(work, self), finished
        self.status.setText(message)
        self._sync()
        # A bound method of this dialog, so that Qt runs it on the UI thread.
        self.job.finished.connect(self._job_finished)
        self.job.start()

    def _job_finished(self):
        job, self.job = self.job, None
        self.status.clear()
        self._sync()
        if job.error:
            self.refresh()
            self._show_error(job.error)
        else:
            self._when_finished(job.result)
        job.deleteLater()

    def _sync(self, *_args):
        idle = self.job is None
        self.tabs.setEnabled(idle)
        self.close_button.setEnabled(idle)
        self.fit_button.setEnabled(self._source() is not None)
        self.save_fit_button.setEnabled(self.fits is not None)
        for box in self.grid_spins:
            box.setEnabled(self.grid_box.currentIndex() == 1)
        self.extract_button.setEnabled(self.s_parameters is not None)
        self.use_button.setEnabled(self.extraction is not None)
        self.save_extract_button.setEnabled(self.extraction is not None)

    def refresh(self):
        self._sync()
        extracting = self.tabs.currentIndex() == 1
        self.report.setPlainText('\n'.join(self._extraction_text() if extracting else self._fit_text()))
        self._draw(self._extraction_curves() if extracting else self._fit_curves())

    def _fit_text(self):
        source = self._source()
        if source is None:
            return ['Open a material CSV, or add materials to Material Explorer first.']
        lines = [source.note, ''] if source.note else []
        if self.checks is not None:
            lines += ['Causality check'] + [check if isinstance(check, str) else check.text()
                                            for check in self.checks]
        if self.fits is not None:
            lines += ['', 'Fit'] + [fit.text() for fit in self.fits]
        return lines

    def _extraction_text(self):
        if self.extraction is None:
            return ['Open a file, enter the sample details, then Extract.' if self.s_parameters is None else
                    'Enter the sample details, then Extract.']
        x = self.extraction
        middle = x.freq_ghz.size//2
        return [f'{x.freq_ghz.size} rows, phase branch {x.branch}. At {x.freq_ghz[middle]:g} GHz: '
                f'ε = {_complex(x.eps[middle])}, μ = {_complex(x.mu[middle])}.',
                'Shaded: range for the assumed S-parameter error.'] + ['• ' + note for note in x.notes]

    def _fit_curves(self):
        source = self._source()
        if source is None:
            return []
        curves = [('Data', source.table.freq_ghz, np.array(source.table.eps_r), np.array(source.table.mu_r),
                   'plot_line_freq', '-', None)]
        if self.checks is not None and not any(isinstance(check, str) for check in self.checks):
            eps, mu = self.checks
            curves.append(('Expected from loss', eps.freq_ghz, eps.expected_real, mu.expected_real,
                           'plot_worst', '--', None))
        if self.fits is not None:
            f = np.array(source.table.freq_ghz)
            curves.append(('Fit', f, self.fits[0](f), self.fits[1](f), 'plot_line_angle', ':', None))
        return curves

    def _extraction_curves(self):
        x = self.extraction
        if x is None:
            return []
        return [('Extracted', x.freq_ghz, x.eps, x.mu, 'plot_line_freq', '-', (x.eps_error, x.mu_error))]

    def _draw(self, curves):
        colors = self.colors
        self.figure.patch.set_facecolor(str(colors.get('plot_bg', '#ffffff')))
        for legend in list(self.figure.legends):
            legend.remove()
        for axis, (title, family, part) in zip(self.axes, PANELS):
            axis.clear()
            limits = []
            for label, f, eps, mu, color, line, errors in curves:
                values = eps if family == 'eps_r' else mu
                if part == 'imag' and not np.iscomplexobj(values):
                    continue  # the check predicts the real part only
                values = getattr(np.asarray(values), part)
                shade = str(colors.get(color, '#0369a1'))
                axis.plot(f, values, line, color=shade, label=label, linewidth=2.2 if line == ':' else 1.5,
                          marker='o' if len(f) == 1 else None)
                limits.append(values)
                if errors is not None:
                    size = errors[0 if family == 'eps_r' else 1]
                    axis.fill_between(f, values - size, values + size, color=shade, alpha=0.2, linewidth=0)
            if limits:
                # Error ranges can be huge at a half wave; scale to the values.
                low = min(np.percentile(v, 1) for v in limits)
                high = max(np.percentile(v, 99) for v in limits)
                pad = max(0.15*(high - low), 0.02*max(abs(low), abs(high)), 1e-3)
                axis.set_ylim(low - pad, high + pad)
            axis.set_title(title, fontsize=9)
            axis.set_xlabel('Frequency (GHz)', fontsize=8)
            axis.tick_params(labelsize=8)
            if colors:
                style_axis(axis, colors)
            axis.grid(True, color=str(colors.get('plot_grid', '#cbd5e1')), alpha=0.3)
        if len(curves) > 1:
            self.figure.legend(*self.axes[0].get_legend_handles_labels(), loc='outside upper center', ncols=3,
                               fontsize=8, frameon=False, labelcolor=str(colors.get('plot_text', '#0f172a')))
        self.canvas.draw_idle()

    def done(self, result):
        if self.job is None:
            super().done(result)

    def closeEvent(self, event):
        if self.job is not None:
            event.ignore()
        else:
            super().closeEvent(event)


def _check(table):
    """Checks for ε and μ, or one message when there are too few rows."""
    try:
        return (check_causality(table.freq_ghz, table.eps_r, EPSILON),
                check_causality(table.freq_ghz, table.mu_r, MU))
    except ValueError as exc:
        return (str(exc),)


def _complex(value):
    return f'{value.real:.4g} {"−" if value.imag <= 0 else "+"} {abs(value.imag):.3g}j'
