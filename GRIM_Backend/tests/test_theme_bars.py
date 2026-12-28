"""Scroll bars, bars between panels and table corners follow GRIM's theme, whatever Windows is set to.

Gray texts can be read in every theme.
"""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage, QPalette
from PySide6.QtWidgets import (QAbstractButton, QApplication, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QSplitter, QTabBar, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from GRIM_Backend.assembly.mirror_choice import MirrorChoice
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

    def test_the_check_mark_of_a_selected_part_can_be_seen(self):
        self.window.setObjectName("vehicleAssemblyPanel")
        table = QTableWidget(2, 1)
        for row, state in enumerate((Qt.CheckState.Checked, Qt.CheckState.Unchecked)):
            table.setItem(row, 0, QTableWidgetItem())
            table.item(row, 0).setCheckState(state)
        self.window.layout().addWidget(table)
        for name, palette in APPLICATION_PALETTES.items():
            with self.subTest(name):
                self.window.setStyleSheet(build_qss(palette))
                table.setCurrentCell(-1, -1)
                shown = []
                for row in range(2):
                    table.selectRow(row)
                    place, seen = table.visualRect(table.model().index(row, 0)), self.luminance(table.viewport())
                    scale = seen.shape[1] / table.viewport().width()
                    top, left, side = (round(scale * size) for size in (place.top(), place.left(), 24))
                    shown.append(seen[top:top + round(scale * place.height()), left:left + side] + .05)
                checked, empty = shown
                self.assertGreater(np.maximum(checked / empty, empty / checked).max(), 4.5)

    def test_the_mirror_buttons_have_a_circle(self):
        """Also the ones that are not chosen, else nothing says that they can be clicked."""
        choice = MirrorChoice("line")
        choice.show_axis("y")
        self.window.layout().addWidget(choice)
        for name, palette in APPLICATION_PALETTES.items():
            with self.subTest(name):
                self.window.setStyleSheet(build_qss(palette))
                for button in choice.axes.values():
                    seen = self.luminance(button)
                    circle = seen[:, :round(18 * seen.shape[1] / button.width())]
                    self.assertGreater((circle.max() + .05) / (circle.min() + .05), 3)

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


class GrayTexts(unittest.TestCase):
    def test_they_can_be_read(self):
        self.app = QApplication.instance() or QApplication([])
        for name, palette in APPLICATION_PALETTES.items():
            labels, button = [QLabel("Plot Tools"), QLabel("What a choice does")], QPushButton("Save")
            for label, kind in zip(labels, ("plotCommonLabel", "hint")):
                label.setObjectName(kind)
            button.setEnabled(False)
            for widget in (*labels, button):
                self.addCleanup(widget.deleteLater)
                widget.setStyleSheet(build_qss(palette))
                widget.ensurePolished()

            def contrast(color, back):
                light, dark = sorted((luminance(QColor(c).getRgb()[:3]) for c in (color, back)), reverse=True)
                return (light + .05) / (dark + .05)
            with self.subTest(name):
                for label in labels:
                    text = label.palette().color(QPalette.ColorRole.WindowText)
                    self.assertEqual(text, QColor(palette["muted"]))
                    for back in ("win_bg", "panel_bg", "head_bg"):
                        self.assertGreater(contrast(text, palette[back]), 4.5)
                if not palette["is_dark"]:     # What is switched off stays paler than a gray text.
                    off = button.palette().color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText)
                    self.assertLess(contrast(off, palette["win_bg"]), 3.)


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
