"""Assembly: double-click a wing whose only section was removed. Right: a file dialog or a message, and no error."""
import sys
import traceback
from kit import *
from PySide6 import QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
panel, space = open_tab()
add_wing((0., 0., 0.), (0., 1., 0.))
page, parts = panel.wing_page, panel.findChild(QtWidgets.QTableWidget, 'vehicleParts')
page.table.selectRow(0)
page.remove_section_button.click()
settle()
print('sections left:', page.table.rowCount())
row = next(r for r in range(parts.rowCount()) if any(parts.item(r, c) and 'Wing' in parts.item(r, c).text() for c in range(parts.columnCount())))
found = []
sys.excepthook = lambda kind, value, tb: found.append(f'{kind.__name__}: {value}, in {traceback.extract_tb(tb)[-1].name}')
p.files.append(str(p.work / 'rod.geo'))
spot = parts.visualItemRect(parts.item(row, 3)).center()
print('the parts list shows:', parts.item(row, 1).text(), '|', parts.item(row, 3).text())
for press in (QTest.mouseClick, QTest.mouseDClick):
    press(parts.viewport(), Qt.LeftButton, Qt.NoModifier, spot)
settle()
sys.excepthook = sys.__excepthook__
print('double click on the wing:', found or 'no error')
