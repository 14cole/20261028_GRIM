"""Geometry validation should distinguish expected joins and show every reported finding."""
import math
import os
from pathlib import Path
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox, QTabWidget, QTextBrowser

from ghost_backend.geometry.io import Segment
from ghost_backend.geometry.validation import GeometryAudit
from ghost_backend.ui.geometry import GeometryTab


class SegmentJoinTest(unittest.TestCase):
    def test_split_boundary_and_missing_edge(self):
        n = 48
        points = [(math.cos(i * math.tau / n), -math.sin(i * math.tau / n)) for i in range(n)]
        segments = [
            Segment(f"edge_{i}", "2", ["2", "-20", "0", "0", "0"],
                    [start[0], end[0]], [start[1], end[1]])
            for i, (start, end) in enumerate(zip(points, points[1:] + points[:1]))
        ]
        findings, rows = GeometryAudit(segments, [], [], ".").run()
        self.assertFalse(rows)
        self.assertEqual([severity for severity, _, _ in findings], ["INFO"])
        self.assertIn(str(n), findings[0][2])

        findings, rows = GeometryAudit(segments[:-1], [], [], ".").run()
        dangling_rows = {row for severity, row, text in findings
                         if severity == "WARN" and "dangling endpoint" in text}
        self.assertEqual(dangling_rows, {0, n - 2})
        self.assertEqual(rows, dangling_rows)

        for segment in segments:
            segment.x.reverse()
            segment.y.reverse()
        findings, rows = GeometryAudit(segments, [], [], ".").run()
        self.assertTrue(any(level == "ERROR" and "winding" in text for level, _, text in findings))
        self.assertEqual(rows, set(range(n)))


class ValidationPopupTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.geometry = GeometryTab()
        self.addCleanup(self.geometry.deleteLater)
        self.addCleanup(self.geometry.close)

    def open_report(self, findings):
        # Dismiss any legacy blocking message box so a regression fails the test
        # instead of hanging an unattended macOS or offscreen Linux run.
        def close_message_box():
            popup = self.app.activeModalWidget()
            if isinstance(popup, QMessageBox):
                popup.reject()

        QTimer.singleShot(0, close_message_box)
        self.geometry._validation_ready(self.geometry._validation_version, (findings, set()))
        self.app.processEvents()
        dialog = next(d for d in self.geometry.findChildren(QDialog) if d.isVisible())
        tabs = dialog.findChild(QTabWidget)
        self.assertIsNotNone(tabs)
        return tabs

    def test_long_mixed_report_keeps_all_messages_in_their_own_tabs(self):
        findings = [
            (level, -1, f"{level} finding #{i:02d}.")
            for i in range(40) for level in ("INFO", "WARN", "ERROR")
        ]
        tabs = self.open_report(findings)
        self.assertEqual(tabs.tabText(tabs.currentIndex()), "Errors (40)")
        for i, (level, title) in enumerate((("ERROR", "Errors"), ("WARN", "Warnings"),
                                            ("INFO", "Information"))):
            self.assertEqual(tabs.tabText(i), f"{title} (40)")
            tabs.setCurrentIndex(i)
            self.app.processEvents()
            page = tabs.currentWidget()
            text = page if isinstance(page, QTextBrowser) else page.findChild(QTextBrowser)
            self.assertTrue(text.isReadOnly())
            self.assertGreater(text.verticalScrollBar().maximum(), 0)
            reported = text.toPlainText()
            for severity, _, message in findings:
                self.assertEqual(message in reported, severity == level)

    def test_warning_precedes_information_and_locates_segment(self):
        file_path = Path(__file__).resolve().parents[3] / "airfoil.geo"
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(file_path), "")), \
                patch.object(QMessageBox, "information", return_value=QMessageBox.Ok):
            self.assertTrue(self.geometry.load_geo())
        message = "Check <material> on sheet A & B."
        tabs = self.open_report([("INFO", -1, "Expected join."), ("WARN", 1, message)])
        self.assertEqual(tabs.tabText(tabs.currentIndex()), "Warnings (1)")
        browser = tabs.currentWidget()
        if not isinstance(browser, QTextBrowser):
            browser = browser.findChild(QTextBrowser)
        self.assertIn(message, browser.toPlainText())
        self.assertIn('href="#1"', browser.toHtml())
        browser.anchorClicked.emit(QUrl("#1"))
        self.assertEqual(self.geometry.table.currentRow(), 1)

    def test_empty_report(self):
        tabs = self.open_report([])
        self.assertEqual(tabs.tabText(tabs.currentIndex()), "Errors (0)")

    def test_clean_with_join_information(self):
        tabs = self.open_report([("INFO", -1, "48 segments have both ends joined.")])
        self.assertEqual(tabs.tabText(tabs.currentIndex()), "Information (1)")


if __name__ == "__main__":
    unittest.main()
