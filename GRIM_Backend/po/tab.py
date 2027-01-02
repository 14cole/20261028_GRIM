"""The places of PO Solver and Full Wave in the main window; each loads when its tab is opened."""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

PO_TAB_TITLE, FULL_WAVE_TAB_TITLE = "PO Solver", "Full Wave"


class Solving(QObject):
    """What goes on in the tabs of one window: their runs share the computer and its files."""

    changed = Signal()                      # a run has begun or ended

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pages = []                     # those that have been opened

    def goes_on(self):
        """Whether any run goes on."""
        return any(page.goes_on() for page in self.pages)

    def taken(self):
        """The files that runs will still write."""
        return [path for page in self.pages for path in page.will_write()]

    def writes(self, path):
        """The page with a run that will write this file, or None."""
        return next((page for page in self.pages
                     if path.lower() in (each.lower() for each in page.will_write())), None)


class SolverTab(QWidget):
    """Hosts the page of a solver, or says why it cannot be used."""

    status_changed = Signal(str)
    show_in_plotting = Signal(object)
    use_in_assembly = Signal(object)

    def __init__(self, parent=None, settings=None, *, full_wave=False, solving=None):
        super().__init__(parent)
        self.title, self._full_wave = FULL_WAVE_TAB_TITLE if full_wave else PO_TAB_TITLE, full_wave
        self.workspace, self._settings, self._solving = None, settings, solving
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
            from GRIM_Backend.po.workspace import SolverWorkspace
            self.workspace = SolverWorkspace(
                self, self._settings, full_wave=self._full_wave, solving=self._solving)
        except Exception as exc:
            message = QLabel(
                f"{self.title} is unavailable. Keep tools/GHOST with this GRIM checkout, then "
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
