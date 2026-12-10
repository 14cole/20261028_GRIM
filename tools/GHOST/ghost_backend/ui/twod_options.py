"""Independent linear-solver and specified-mesh controls for 2-D runs."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QFormLayout, QHBoxLayout, QLabel, QWidget
from ghost_backend.ui.table_editors import ScrollSafeComboBox as QComboBox, ScrollSafeSpinBox

from ghost_backend.runs.controls import (FACTORIZATION_LABELS, DIAGNOSTIC_FACTORIZATION_LABELS,
                                        pop_density_override, run_control_options)


class TwoDOptionsWidget(QWidget):
    changed = Signal()

    def __init__(self, parent=None, *, mesh_form=None, bistatic=False):
        super().__init__(parent)
        self._bistatic = bistatic
        self._workflow = None if bistatic else 'automatic'
        self.form = QFormLayout(self)
        self.form.setContentsMargins(0, 0, 0, 0)
        self.mesh_form = self.form if mesh_form is None else mesh_form
        self.factorization = QComboBox()
        self._set_factorization_choices()
        if bistatic:
            self.factorization.setToolTip(
                'Dense is the default. Compressed can use less matrix memory and may take longer.')
        else:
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
        self.order.setAccessibleName('Polynomial order')
        self.mesh_form.addRow('Polynomial order', self.order)
        self.density_mode = QComboBox()
        self.density_mode.setAccessibleName('Mesh density')
        self.density_mode.addItem('Use geometry settings', 'geometry')
        self.density_mode.addItem('Panels per wavelength', 'panels_per_wavelength')
        self.density_mode.addItem('Panels per primitive', 'panels_per_primitive')
        self.density_mode.setToolTip(
            'Use the N values in the geometry or override all segments for this run.')
        self.panels_per_wavelength = ScrollSafeSpinBox()
        self.panels_per_wavelength.setRange(1, 2_147_483_647)
        self.panels_per_wavelength.setValue(20)
        self.panels_per_wavelength.setAccessibleName('Panels per wavelength')
        self.panels_per_wavelength.setToolTip(
            'Panels per material wavelength. The frequency, material, and specified '
            'mesh sizing determine the panel count for each drawn primitive.')
        self.panels_per_primitive = ScrollSafeSpinBox()
        self.panels_per_primitive.setRange(1, 100_000)
        self.panels_per_primitive.setAccessibleName('Panels per primitive')
        self.panels_per_primitive.setToolTip(
            'Panels for each drawn primitive, before optional grading.')
        self.density_row = QWidget()
        density_fields = QHBoxLayout(self.density_row)
        density_fields.setContentsMargins(0, 0, 0, 0)
        density_fields.addWidget(self.density_mode, 1)
        density_fields.addWidget(self.panels_per_wavelength)
        density_fields.addWidget(self.panels_per_primitive)
        density_label = QLabel('Mesh density')
        density_label.setBuddy(self.density_mode)
        self.mesh_form.addRow(density_label, self.density_row)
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
        self.mesh_form.addRow(self.density_note)
        self.grading = QCheckBox('Grade corners, open ends, and material junctions')
        self.grading.setChecked(True)
        self.grading.setToolTip(
            'Clustering can add or redistribute panels, including in a single-mesh solve. '
            'Keep the grading used when validating your mesh; turn it off for an already '
            'specified panel layout that needs no additional grading.')
        self.form.addRow(self.grading)
        for combo in (self.factorization, self.mesh, self.order, self.density_mode):
            combo.currentIndexChanged.connect(lambda *_: self.changed.emit())
        self.density_mode.currentIndexChanged.connect(self._sync_mesh_rows)
        for editor in (self.panels_per_wavelength, self.panels_per_primitive):
            editor.valueChanged.connect(lambda *_: self.changed.emit())
        self.enforce_mesh_density.toggled.connect(self._sync_mesh_rows)
        self.enforce_mesh_density.toggled.connect(lambda *_: self.changed.emit())
        self.grading.toggled.connect(lambda *_: self.changed.emit())
        self._sync_mesh_rows()

    def _set_factorization_choices(self, selected=None):
        self.factorization.clear()
        choices = ('dense', 'compressed') if self._bistatic else FACTORIZATION_LABELS
        for key in choices:
            self.factorization.addItem(FACTORIZATION_LABELS[key], key)
        if selected in DIAGNOSTIC_FACTORIZATION_LABELS and not self._bistatic:
            self.factorization.addItem(DIAGNOSTIC_FACTORIZATION_LABELS[selected], selected)
        if selected is not None:
            self.factorization.setCurrentIndex(self.factorization.findData(selected))

    def _sync_mesh_rows(self):
        specified = self._workflow in ('single', 'check')
        single = self._workflow == 'single'
        if self._bistatic:
            self.form.setRowVisible(self.factorization, single)
        self.form.setRowVisible(self.mesh, specified and not self._bistatic)
        self.form.setRowVisible(self.enforce_mesh_density, single)
        self.mesh_form.setRowVisible(self.order, specified)
        self.mesh_form.setRowVisible(self.density_row, single)
        mode = self.density_mode.currentData()
        self.panels_per_wavelength.setVisible(mode == 'panels_per_wavelength')
        self.panels_per_primitive.setVisible(mode == 'panels_per_primitive')
        self.mesh_form.setRowVisible(self.density_note, single and not self.enforce_mesh_density.isChecked())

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
            mode = self.density_mode.currentData()
            if mode == 'panels_per_wavelength':
                controls[mode] = self.panels_per_wavelength.value()
            elif mode == 'panels_per_primitive':
                controls[mode] = self.panels_per_primitive.value()
            if not self.enforce_mesh_density.isChecked():
                controls['enforce_mesh_density'] = False
        return controls

    def set_value(self, controls):
        """Restore explicit saved choices, including diagnostic backend settings."""
        controls = dict(controls or {})
        overrides = pop_density_override(controls)
        if self._bistatic:
            controls.setdefault('factorization', 'dense')
            controls.setdefault('mesh_strategy', 'global')
        value = run_control_options(controls)
        if self._bistatic:
            from ghost_backend.execution.options import validate_for_run
            validate_for_run(value, scattering='bistatic')
        blocked = self.blockSignals(True)
        try:
            self._set_factorization_choices(value['factorization'])
            if value['mesh_strategy'] != 'adaptive':
                self.mesh.setCurrentIndex(self.mesh.findData(value['mesh_strategy']))
                self.order.setCurrentIndex(self.order.findData(value['basis_order']))
            self.grading.setChecked(value['mesh_grading'])
            self.density_mode.setCurrentIndex(self.density_mode.findData(next(iter(overrides), 'geometry')))
            self.panels_per_wavelength.setValue(overrides.get('panels_per_wavelength', 20))
            self.panels_per_primitive.setValue(overrides.get('panels_per_primitive', 1))
            self.enforce_mesh_density.setChecked(value['enforce_mesh_density'])
            if self._bistatic:
                self._workflow = 'single' if self._workflow else None
            elif value['mesh_strategy'] == 'adaptive':
                self._workflow = 'automatic'
            elif overrides or not value['enforce_mesh_density']:
                self._workflow = 'single'
            elif self._workflow not in ('single', 'check'):
                self._workflow = 'check'
            self._sync_mesh_rows()
        finally:
            self.blockSignals(blocked)
        self.changed.emit()
