"""The plot canvas and the frame that keeps it whole in a low window."""
from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from PySide6.QtCore import QEvent, QSize
from PySide6.QtWidgets import QFrame, QScrollArea

from GRIM_Backend.plotting.low_plots import fit_labels, has_panels, lowest_height


class PlotCanvas(FigureCanvasQTAgg):
    """A canvas on which labels and titles fit, however small it is, and as high as the plot needs."""

    def draw(self) -> None:
        if self.minimumHeight() != lowest_height(self.figure):
            self.setMinimumHeight(lowest_height(self.figure))
        fit_labels(self.figure, self.get_renderer())
        super().draw()
        for _ in range(8 if has_panels(self.figure) else 1):  # The layout moves with the size of the titles.
            if not fit_labels(self.figure, self.get_renderer()):
                break
            super().draw()


class PlotFrame(QFrame):
    """A plot and the controls around it."""

    def heightForWidth(self, width: int) -> int:
        # The scroll area asks for this. A canvas hints at the size it has at
        # the moment, so going by the hints the frame could never shrink.
        return self.layout().totalMinimumHeightForWidth(width)


class PlotScrollArea(QScrollArea):
    """Narrower margins in a low window, then scrolling.

    Without it the controls would lie over the plot, or stretch the window
    beyond the screen.
    """

    LOW = 480

    def __init__(self, frame: PlotFrame) -> None:
        super().__init__()
        self.setObjectName("plotScroll")
        self.setStyleSheet("QScrollArea#plotScroll { border: none; background: transparent; }")
        self.setWidgetResizable(True)
        self.setWidget(frame)

    def minimumSizeHint(self) -> QSize:
        width = self.widget().minimumSizeHint().width()
        if self.height() < self.LOW:
            width += self.verticalScrollBar().sizeHint().width()
        return QSize(width, 200)

    def event(self, event) -> bool:
        if event.type() == QEvent.LayoutRequest:
            self.updateGeometry()
        return super().event(event)

    def resizeEvent(self, event) -> None:
        edge, gap = (4, 4) if self.height() < self.LOW else (20, 12)
        layout = self.widget().layout()
        if layout.spacing() != gap:
            layout.setContentsMargins(20, edge, 20, edge)
            layout.setSpacing(gap)
        super().resizeEvent(event)
