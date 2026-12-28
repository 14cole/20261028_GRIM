"""Matplotlib widgets that every FREDDY results page shares."""
from __future__ import annotations

from PySide6.QtCore import QSize
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT


class PlotToolbar(NavigationToolbar2QT):
    """Navigation tools; each page adds its own save and export actions."""
    toolitems = tuple(item for item in NavigationToolbar2QT.toolitems
                      if item[0] in ('Home', 'Back', 'Forward', 'Pan', 'Zoom', None))

    def __init__(self, canvas, parent):
        super().__init__(canvas, parent)
        self.setIconSize(QSize(18, 18))
        self.setMaximumHeight(34)

    def add_command(self, text, callback):
        action = self.addAction(text)
        action.triggered.connect(lambda *_: callback())
        return action


class ScrollingCanvas(FigureCanvasQTAgg):
    """A canvas taller than its page: the wheel scrolls the page."""

    def wheelEvent(self, event):
        event.ignore()
