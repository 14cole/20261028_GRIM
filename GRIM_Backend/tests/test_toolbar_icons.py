"""The icons of Matplotlib's tool bars can be seen in every theme."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
import numpy as np
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from GRIM_Backend.ui.palette import APPLICATION_PALETTES
from GRIM_Backend.ui.theme import build_qss


def luminance(rgb):
    c = np.asarray(rgb) / 255
    return np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4) @ [.2126, .7152, .0722]


def contrast(button, background):
    """Contrast ratio between the solid points of a button's icon and a color. 1 is invisible."""
    image = button.defaultAction().icon().pixmap(24, 24).toImage().convertToFormat(QImage.Format.Format_RGBA8888)
    pixels = np.frombuffer(image.constBits(), np.uint8).reshape(-1, 4)
    ink = luminance(pixels[pixels[:, 3] > 250][:, :3].mean(0))
    back = luminance(QColor(background).getRgb()[:3])
    return (max(ink, back) + .05) / (min(ink, back) + .05)


class ToolbarIcons(unittest.TestCase):
    def test_every_icon_stands_out_in_every_theme(self):
        app = QApplication.instance() or QApplication([])
        window = QWidget()
        canvas = FigureCanvasQTAgg(Figure())
        toolbar = NavigationToolbar2QT(canvas, window)
        layout = QVBoxLayout(window)
        layout.addWidget(toolbar)
        layout.addWidget(canvas)
        window.show()
        self.addCleanup(window.close)
        # One window for all themes, because the theme can be changed while GRIM is open.
        for name, palette in APPLICATION_PALETTES.items():
            window.setStyleSheet(build_qss(palette))
            app.processEvents()
            for action in toolbar.actions():
                if action.icon().isNull():
                    continue
                with self.subTest(theme=name, icon=action.text()):
                    self.assertGreater(contrast(toolbar.widgetForAction(action), palette["panel_bg"]), 3)


if __name__ == "__main__":
    unittest.main()
