"""Independent linear-solver and specified-mesh controls for 2-D runs."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QFormLayout, QLabel, QWidget
from ghost_backend.ui.table_editors import ScrollSafeComboBox as QComboBox, ScrollSafeSpinBox

from ghost_backend.runs.controls import (FACTORIZATION_LABELS, DIAGNOSTIC_FACTORIZATION_LABELS,
                                        run_control_options)


class TwoDOptionsWidget(QWidget):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._workflow = 'automatic'
        self.form = QFormLayout(self)
        self.form.setContentsMargins(0, 0, 0, 0)
        self.factorization = QComboBox()
        for key, label in FACTORIZATION_LABELS.items():
            self.factorization.addItem(label, key)
        self.factorization.setToolTip(
            'Automatic chooses Dense for smaller systems when RAM permits and Compressed '
            'for larger or memory-limited systems. Explicit choices stay fixed. '
            'Mesh checking does not change your selected policy.')
        self.form.addRow('Linear solver', self.factorization)
        self.mesh = QComboBox()
        self.mesh.addItem('Global wavelength sizing', 'global')
        self.mesh.addItem('Local material sizing', 'local')
        self.mesh.setToolTip(
            'Global sizes wavelength-based counts using the controlling material wavelength. '
            'Local uses local material sizing. A failed '
            'Local mesh comparison can retry Global sizing with the same linear solver.')
        self.form.addRow('Specified mesh sizing', self.mesh)
        self.order = QComboBox()
        for degree in (1, 2, 3):
            self.order.addItem('P{} ({})'.format(degree, ('linear', 'quadratic', 'cubic')[degree - 1]), degree)
        self.order.setToolTip('Set the polynomial degree on each panel. Higher orders add unknowns per panel.')
        self.form.addRow('Polynomial order', self.order)
        self.panels_per_primitive = ScrollSafeSpinBox()
        self.panels_per_primitive.setRange(0, 100_000)
        self.panels_per_primitive.setSpecialValueText('Use geometry N')
        self.panels_per_primitive.setToolTip(
            'Enter a positive panel count for every drawn primitive, before optional grading. '
            'This run uses the override without editing the geometry.')
        self.form.addRow('N for all segments', self.panels_per_primitive)
        self.enforce_mesh_density = QCheckBox('Enforce minimum panels per wavelength')
        self.enforce_mesh_density.setChecked(True)
        self.enforce_mesh_density.setToolTip(
            'Reject explicit N values that fall below the minimum density. '
            'Clear this to test a coarser mesh and check convergence yourself.')
        self.form.addRow(self.enforce_mesh_density)
        self.density_note = QLabel(
            'Panels with |k|L > 3 can give inaccurate fields even with a small residual. '
            'Compare the fields with a denser mesh before relying on this result.')
        self.density_note.setWordWrap(True)
        self.form.addRow(self.density_note)
        self.grading = QCheckBox('Grade corners, open ends, and material junctions')
        self.grading.setChecked(True)
        self.grading.setToolTip(
            'Clustering can add or redistribute panels, including in a single-mesh solve. '
            'Keep the grading used when validating your mesh; turn it off for an already '
            'specified panel layout that needs no additional grading.')
        self.form.addRow(self.grading)
        self.mesh_note = QLabel(
            'Geometry N of zero or less uses wavelength sizing. A positive N sets the '
            'number of panels per drawn primitive before grading.')
        self.mesh_note.setWordWrap(True)
        self.form.addRow(self.mesh_note)
        for combo in (self.factorization, self.mesh, self.order):
            combo.currentIndexChanged.connect(lambda *_: self.changed.emit())
        self.panels_per_primitive.valueChanged.connect(lambda *_: self.changed.emit())
        self.enforce_mesh_density.toggled.connect(self._sync_mesh_rows)
        self.enforce_mesh_density.toggled.connect(lambda *_: self.changed.emit())
        self.grading.toggled.connect(lambda *_: self.changed.emit())
        self._sync_mesh_rows()

    def _sync_mesh_rows(self):
        for widget in (self.mesh, self.order, self.mesh_note):
            self.form.setRowVisible(widget, self._workflow in ('single', 'check'))
        for widget in (self.panels_per_primitive, self.enforce_mesh_density):
            self.form.setRowVisible(widget, self._workflow == 'single')
        self.form.setRowVisible(self.density_note, self._workflow == 'single'
                                and not self.enforce_mesh_density.isChecked())

    def set_mesh_workflow(self, workflow):
        """Keep manual selections when switching workflows, applying them only where visible."""
        if workflow != self._workflow:
            self._workflow = workflow
            self._sync_mesh_rows()
            self.changed.emit()

    def value(self):
        automatic = self._workflow == 'automatic'
        controls = dict(factorization=self.factorization.currentData(),
                        mesh_strategy='adaptive' if automatic else self.mesh.currentData(),
                        basis_order=1 if automatic else self.order.currentData(),
                        mesh_grading=self.grading.isChecked())
        if self._workflow == 'single':
            if self.panels_per_primitive.value():
                controls['panels_per_primitive'] = self.panels_per_primitive.value()
            if not self.enforce_mesh_density.isChecked():
                controls['enforce_mesh_density'] = False
        return controls

    def set_value(self, controls):
        """Restore explicit saved choices, including diagnostic backend settings."""
        controls = dict(controls or {})
        panels_per_primitive = controls.pop('panels_per_primitive', None)
        value = run_control_options(controls)
        blocked = self.blockSignals(True)
        try:
            self.factorization.clear()
            for key, label in FACTORIZATION_LABELS.items():
                self.factorization.addItem(label, key)
            mode = value['factorization']
            if mode in DIAGNOSTIC_FACTORIZATION_LABELS:
                self.factorization.addItem(DIAGNOSTIC_FACTORIZATION_LABELS[mode], mode)
            self.factorization.setCurrentIndex(self.factorization.findData(mode))
            if value['mesh_strategy'] != 'adaptive':
                self.mesh.setCurrentIndex(self.mesh.findData(value['mesh_strategy']))
                self.order.setCurrentIndex(self.order.findData(value['basis_order']))
            self.grading.setChecked(value['mesh_grading'])
            self.panels_per_primitive.setValue(panels_per_primitive or 0)
            self.enforce_mesh_density.setChecked(value['enforce_mesh_density'])
            if value['mesh_strategy'] == 'adaptive':
                self._workflow = 'automatic'
            elif panels_per_primitive or not value['enforce_mesh_density']:
                self._workflow = 'single'
            elif self._workflow not in ('single', 'check'):
                self._workflow = 'check'
            self._sync_mesh_rows()
        finally:
            self.blockSignals(blocked)
        self.changed.emit()
