"""The place of the PO solver in the main window; the solver loads when its tab is opened."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

PO_TAB_TITLE = "PO Solver"


class PoSolverTab(QWidget):
    """Hosts the PO solver, or says why it cannot be used."""

    status_changed = Signal(str)
    show_in_plotting = Signal(object)
    use_in_assembly = Signal(object)

    def __init__(self, parent=None, settings=None):
        super().__init__(parent)
        self.workspace, self._settings = None, settings
        self._tried, self._palette = False, None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

    def showEvent(self, event):
        super().showEvent(event)
        self.ensure_loaded()

    def ensure_loaded(self):
        """Create the solver page once, when it is first needed."""
        if self._tried:
            return self.workspace is not None
        self._tried = True
        try:
            from GRIM_Backend.po.workspace import PoSolverWorkspace
            self.workspace = PoSolverWorkspace(self, self._settings)
        except Exception as exc:
            message = QLabel(
                "The PO solver is unavailable. Keep tools/GHOST with this GRIM checkout, then "
                f"restart GRIM.\n\nDetails: {exc}", self)
            message.setWordWrap(True)
            self.layout().addWidget(message)
            return False
        self.layout().addWidget(self.workspace)
        self.workspace.status_changed.connect(self.status_changed)
        self.workspace.show_in_plotting.connect(self.show_in_plotting)
        self.workspace.use_in_assembly.connect(self.use_in_assembly)
        if self._palette is not None:
            self.workspace.apply_application_palette(self._palette)
        return True

    def apply_application_palette(self, palette):
        self._palette = dict(palette)
        if self.workspace is not None:
            self.workspace.apply_application_palette(self._palette)

    def job_is_running(self):
        return self.workspace is not None and self.workspace.job_is_running()

    def request_cancel(self):
        if self.workspace is not None:
            self.workspace.request_cancel()
