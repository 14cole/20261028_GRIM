"""Scroll bars, bars between panels and table corners follow GRIM's theme, whatever Windows is set to."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage, QPalette
from PySide6.QtWidgets import (QAbstractButton, QApplication, QHBoxLayout, QLabel, QScrollArea, QSplitter,
                               QTabBar, QTableWidget, QVBoxLayout, QWidget)

from GRIM_Backend.ui.palette import APPLICATION_PALETTES
from GRIM_Backend.ui.theme import build_qss
from test_plot_window import WindowTestCase


def luminance(colors):
    c = np.asarray(colors) / 255
    return np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4) @ [.2126, .7152, .0722]


class Bars(unittest.TestCase):
    """One window with every kind of bar, on a Windows set to light and to dark."""

    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.addCleanup(self.app.setPalette, self.app.palette())
        self.window = QWidget()
        self.addCleanup(self.window.close)
        self.table = QTableWidget(40, 40)
        self.area = QScrollArea()
        content = QWidget()
        QVBoxLayout(content).addWidget(QLabel("Text"))
        content.setMinimumSize(900, 900)
        self.area.setWidget(content)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(6)
        self.splitter.addWidget(self.table)
        self.splitter.addWidget(self.area)
        QHBoxLayout(self.window).addWidget(self.splitter)
        self.window.resize(800, 500)
        self.window.show()

    def luminance(self, widget):
        """Of every point of a widget as it is seen in the window."""
        self.app.processEvents()
        image = self.window.grab().toImage().convertToFormat(QImage.Format.Format_RGBX8888)
        points = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.width(), 4)
        scale = image.width() / self.window.width()
        corner = widget.mapTo(self.window, QPoint(0, 0))
        x, y, right, bottom = (round(v * scale) for v in (
            corner.x(), corner.y(), corner.x() + widget.width(), corner.y() + widget.height()))
        return luminance(points[y:bottom, x:right, :3])

    def test_bars_follow_the_theme(self):
        parts = {"corner of the table": self.table.findChild(QAbstractButton),
                 "bar between the panels": self.splitter.handle(1), "content of a scroll area": self.area.widget(),
                 "vertical scroll bar": self.table.verticalScrollBar(),
                 "horizontal scroll bar": self.area.horizontalScrollBar()}
        for windows in ("white", "#202020"):
            self.app.setPalette(QPalette(QColor(windows)))
            for name, palette in APPLICATION_PALETTES.items():
                self.window.setStyleSheet(build_qss(palette))
                for part, widget in parts.items():
                    with self.subTest(windows=windows, theme=name, part=part):
                        shown = self.luminance(widget)
                        if palette["is_dark"]:
                            self.assertLess((shown > .3).mean(), .05)   # letters
                        else:
                            self.assertGreater(np.median(shown), .4)
                if palette["is_dark"]:
                    for part in ("vertical scroll bar", "horizontal scroll bar"):
                        with self.subTest("easy to find, but not bright", windows=windows, theme=name, part=part):
                            shown = self.luminance(parts[part])
                            contrast = (shown.max() + .05) / (shown.min() + .05)
                            self.assertGreater(contrast, 2.)
                            self.assertLess(contrast, 4.5)


class Window(WindowTestCase):
    def test_qt_is_told_whether_the_theme_is_dark(self):
        with patch("GRIM_Backend.ui.app.QGuiApplication") as application:
            told = application.styleHints.return_value.setColorScheme
            for name, palette in APPLICATION_PALETTES.items():
                with self.subTest(name):
                    self.window._apply_application_palette(name, persist=False)
                    told.assert_called_with(Qt.ColorScheme.Dark if palette["is_dark"] else Qt.ColorScheme.Light)

    def test_the_space_beside_tabs_is_left_to_the_theme(self):
        tabs = self.window.main_tabs
        for name in APPLICATION_PALETTES:
            self.window._apply_application_palette(name, persist=False)
            for index in range(tabs.count()):     # GHOST and FREDDY are made when their tab is opened first.
                tabs.setCurrentIndex(index)
                self.settle()
            bars = self.window.findChildren(QTabBar)
            self.assertIn("Geometry", [bar.tabText(0) for bar in bars])
            for bar in bars:
                with self.subTest(theme=name, tabs=[bar.tabText(number) for number in range(bar.count())]):
                    self.assertFalse(bar.drawBase())


if __name__ == "__main__":
    unittest.main()
