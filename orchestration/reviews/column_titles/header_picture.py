"""How the titles above GHOST's table of segments look in the smallest window and at 1100 x 650, in two themes; printed as pictures (base64, PNG) with the widths.

    ../UPD-024_to_028/run.sh CHECKOUT ../column_titles/header_picture.py
"""
import base64
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE), str(HERE.parent / 'UPD-024_to_028')]
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtWidgets import QFileDialog, QMessageBox, QTableWidget
from look import GEO
from window import open_window, settle

window = open_window(1550, 900)
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i) == 'GHOST')); settle(window, .3)
table = next(t for t in window.main_tabs.currentWidget().findChildren(QTableWidget) if t.columnCount() == 6 and t.horizontalHeaderItem(3).text() == 'IBC/Resistance')
page = table.parentWidget()
while type(page).__name__ != 'GeometryTab':
    page = page.parentWidget()
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(GEO), ''))
QMessageBox.information = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok)
page.load_geo(); settle(window, .5)
themes = {a.text(): a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()}
for theme in ('Dark', 'Windows Classic'):
    themes[theme].trigger(); settle(window, .3)
    for size in ((400, 300), (1100, 650)):
        window.resize(*size); settle(window, .3)
        head = table.horizontalHeader()
        print(f'{theme}, {window.width()} x {window.height()}: table {table.width()}, its viewport {table.viewport().width()}, header {head.width()}, its viewport {head.viewport().width()}, frame {head.frameWidth()}, '
              f'vertical header {table.verticalHeader().width()}, titles need {[head.sectionSizeHint(k) for k in range(6)]}, have {[head.sectionSize(k) for k in range(6)]}')
        buffer = QBuffer(); buffer.open(QIODevice.OpenModeFlag.WriteOnly); head.grab().save(buffer, 'PNG')
        print('PICTURE', base64.b64encode(buffer.data().data()).decode())
sys.stdout.flush(); os._exit(0)
