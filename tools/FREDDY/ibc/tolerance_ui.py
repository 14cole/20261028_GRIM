"""Editor of the per-layer manufacturing bounds used by Inverse Design."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QHeaderView,
                               QLineEdit, QTableWidget, QTableWidgetItem, QVBoxLayout)

from .tolerance_config import DEFAULT_SPEC, DISTRIBUTIONS, PARAMETERS, layer_parameters

UNITS = ('%', 'Absolute')


class BoundsDialog(QDialog):
    """Edits ``layer.tolerances`` in place; a zero bound disables a parameter."""

    def __init__(self, layers, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Per-layer tolerance bounds')
        self.resize(950, 550)
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(['Layer / parameter', '± bound', 'Units', 'Distribution', 'Shared group', 'Loading'])
        self.table.horizontalHeaderItem(4).setToolTip('Parameters with the same name share one factor. Blank: independent.')
        self.table.horizontalHeaderItem(5).setToolTip('Strength of the shared factor, −1 to 1.')
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        for col, width in ((1, 130), (2, 95), (3, 190), (4, 130), (5, 95)):
            self.table.setColumnWidth(col, width)
        layout.addWidget(self.table)
        for index, layer in enumerate(layers):
            for key in layer_parameters(layer.is_sheet):
                self._add_row(index, layer, key)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.accept)
        layout.addWidget(buttons)

    def _add_row(self, index, layer, key):
        spec = {**DEFAULT_SPEC, **layer.tolerances.get(key, {})}
        row = self.table.rowCount()
        self.table.insertRow(row)
        item = QTableWidgetItem(f'{index+1}. {PARAMETERS[key]}')
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        self.table.setItem(row, 0, item)
        bound = QDoubleSpinBox()
        bound.setDecimals(6)
        bound.setRange(0, 1e9)
        bound.setValue(spec['bound'])
        units = QComboBox()
        units.addItems(['%', 'in' if key == 'thickness' else 'Ω/sq' if layer.is_sheet else 'relative'])
        units.setCurrentIndex(UNITS.index(spec['units']))
        distribution = QComboBox()
        distribution.addItems(DISTRIBUTIONS)
        distribution.setCurrentText(spec['distribution'])
        group = QLineEdit(spec['group'])
        group.setMaxLength(80)
        loading = QDoubleSpinBox()
        loading.setRange(-1, 1)
        loading.setSingleStep(.1)
        loading.setDecimals(3)
        loading.setValue(spec['loading'])

        def changed(*_):
            value = dict(bound=bound.value(), units=UNITS[units.currentIndex()], distribution=distribution.currentText(),
                         group=group.text().strip(), loading=loading.value())
            if value == DEFAULT_SPEC:
                layer.tolerances.pop(key, None)
            else:
                layer.tolerances[key] = value
        for col, (widget, signal) in enumerate(((bound, bound.valueChanged), (units, units.currentIndexChanged),
                                                (distribution, distribution.currentTextChanged),
                                                (group, group.textChanged), (loading, loading.valueChanged)), 1):
            self.table.setCellWidget(row, col, widget)
            signal.connect(changed)
