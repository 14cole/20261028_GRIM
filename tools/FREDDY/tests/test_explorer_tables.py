"""Material Explorer's tables mark only what is selected."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtGui import QColor, QHoverEvent
    from PySide6.QtWidgets import QApplication, QProxyStyle, QStyle
    from ibc import ui
except ImportError:
    ui = None


@unittest.skipIf(ui is None, 'PySide6 is not installed')
class ExplorerTables(unittest.TestCase):
    def test_the_cell_at_the_mouse_does_not_look_selected(self):
        """Windows 11 fills it like a selected one where rows have two colors."""
        class Windows11(QProxyStyle):
            def drawPrimitive(self, part, option, painter, widget=None):
                state = option.state
                if (part == QStyle.PrimitiveElement.PE_PanelItemViewItem and widget.alternatingRowColors()
                        and state & QStyle.StateFlag.State_MouseOver and not state & QStyle.StateFlag.State_Selected):
                    painter.fillRect(option.rect, QColor('#0078d7'))
                else:
                    super().drawPrimitive(part, option, painter, widget)

        app = QApplication.instance() or QApplication([])
        style, gui = Windows11('Fusion'), ui.ImpedanceGui()
        self.addCleanup(app.processEvents)
        self.addCleanup(gui.deleteLater)
        explorer = gui.material_explorer
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder)/f'material {i}.csv' for i in range(3)]
            for i, path in enumerate(paths):
                path.write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
                                + ''.join(f'{f}e9,{4 + i},-0.4,1,0\n' for f in range(1, 7)))
            explorer.add_requests(paths)
        explorer.compare_frequency_edit.setText('3')
        explorer.compare_button.click()
        gui._select_mode(gui._mode_labels.index('Material Explorer'))
        gui.resize(1500, 1000)
        gui.show()
        self.addCleanup(gui.hide)
        for dark in (True, False):
            gui.dark_mode_var.set(dark)
            for table in (explorer.frequency_table, explorer.summary_table, explorer.raw_table):
                page = next(i for i in range(explorer.detail_tabs.count())
                            if explorer.detail_tabs.widget(i) in (table, table.parentWidget()))
                explorer.detail_tabs.setCurrentIndex(page)
                table.setStyle(style)
                table.selectRow(0)
                app.processEvents()
                self.assertTrue(table.isVisible())
                for row in (1, 2):  # one of each color
                    with self.subTest(explorer.detail_tabs.tabText(page), row=row, dark=dark):
                        self.compare(table, row)

    def compare(self, table, row):
        own = table.styleSheet()
        place = QPointF(table.visualRect(table.model().index(row, 1)).center())
        self.assertTrue(table.viewport().rect().contains(place.toPoint()))
        pictures = []
        for sheet, at in ((own, None), ('', None), (own, place), ('', place)):
            table.setStyleSheet(sheet)
            at_or_off = at or QPointF(-1, -1)
            QApplication.sendEvent(table.viewport(), QHoverEvent(
                QEvent.Type.HoverMove if at else QEvent.Type.HoverLeave, at_or_off, at_or_off, QPointF(-1, -1)))
            pictures.append(table.viewport().grab().toImage())
        table.setStyleSheet(own)
        without, plain, at_mouse, fault = pictures
        self.assertEqual(without, plain)
        self.assertEqual(at_mouse, without)
        self.assertNotEqual(fault, without)


if __name__ == '__main__':
    unittest.main()
