"""The setting for round bodies in Advanced. All others keep their defaults."""
from PySide6.QtWidgets import QFormLayout, QWidget
from ghost_backend.ui.table_editors import ScrollSafeComboBox as QComboBox
from ghost_backend.bor.options import validate_options


class BorOptionsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        self.quadrature = QComboBox()
        self.quadrature.addItem('Off', 'off')
        self.quadrature.addItem('Compare with finer integration', 'refine')
        self.quadrature.setToolTip('Solves twice on the same mesh and stops when the results differ.')
        form.addRow('Integration accuracy check', self.quadrature)

    def value(self):
        return validate_options(dict(quadrature_check=self.quadrature.currentData()))
