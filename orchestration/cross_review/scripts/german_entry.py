"""A decimal azimuth typed on a German Windows: Interference page and Results of the Assembly tab, and the entries of the PO Solver tab."""
import os, sys
from PySide6.QtCore import QLocale
QLocale.setDefault(QLocale(QLocale.German, QLocale.Germany))
from PySide6.QtWidgets import QApplication, QDoubleSpinBox
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
import numpy as np
app = QApplication([])
from GRIM_Backend.assembly.interference_page import _StoredAngle
from GRIM_Backend.assembly.response_comparison import _AngleBox
for cls in (_StoredAngle, _AngleBox, QDoubleSpinBox):
    for typed in ('47.5', '47,5'):
        b = cls(); b.setDecimals(4); b.setRange(-720, 720); b.setSuffix('°'); b.setKeyboardTracking(False); b.angles = np.array([0., 30., 47.5, 60.]); b.show(); b.setFocus(); b.lineEdit().selectAll(); QTest.keyClicks(b, typed); QTest.keyClick(b, Qt.Key_Return); app.processEvents(); print(cls.__name__, 'typed', typed, '->', b.value(), 'shown as', b.text())
    b = cls(); b.setDecimals(4); b.setRange(-720, 720); b.setSuffix('°'); b.angles = np.array([0., 47.5]); b.setValue(47.5); b.show(); b.setFocus(); shown = b.text(); QTest.keyClick(b, Qt.Key_Return); b.interpretText(); app.processEvents(); print(cls.__name__, 'set to 47.5, shown as', shown, '; after Enter without typing:', b.value())
os._exit(0)
