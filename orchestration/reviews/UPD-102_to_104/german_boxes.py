"""Every number box of the suite that writes its own text, with a German system setting: what is typed, what it holds, what it shows."""
import os, sys
from PySide6.QtCore import QLocale, Qt
QLocale.setDefault(QLocale(QLocale.Language.German, QLocale.Country.Germany))
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
import numpy as np
app = QApplication([])
from GRIM_Backend.assembly.interference_page import _StoredAngle
from GRIM_Backend.assembly.response_comparison import _AngleBox
from GRIM_Backend.ui.engineering_analysis import CompactNumberSpin
from GRIM_Backend.ui.iq_analysis import _NumberSpin
from GRIM_Backend.ui.widgets import PlotNumberSpin
from GRIM_Backend.ui.image_analysis import SampleCoordinateSpinBox
from GRIM_Backend.ui.no_wheel import NoWheelDoubleSpinBox
for cls in (_StoredAngle, _AngleBox, CompactNumberSpin, _NumberSpin, PlotNumberSpin, SampleCoordinateSpinBox, NoWheelDoubleSpinBox):
    said = []
    for typed in ('47.5', '47,5', None):
        b = cls(); b.setDecimals(4); b.setRange(-720, 720); b.setSuffix('°')
        if hasattr(b, 'angles'): b.angles = np.array([0., 30., 47.5, 60.])
        if hasattr(b, 'samples'): b.samples = np.array([0., 30., 47.5, 60.])
        b.setValue(47.5 if typed is None else 10.); b.show(); b.setFocus(); shown = b.text()
        if typed is not None: b.lineEdit().selectAll(); QTest.keyClicks(b, typed)
        else: QTest.keyClick(b, Qt.Key.Key_End); QTest.keyClick(b, Qt.Key.Key_Left); QTest.keyClick(b, Qt.Key.Key_Backspace); QTest.keyClicks(b, '5')       # the same digit again
        QTest.keyClick(b, Qt.Key.Key_Return); app.processEvents()
        good = abs(b.value()-47.5) < 1e-9
        said.append(f'{"typed " + typed if typed else "shown " + shown + ", last digit typed again"} -> {b.value():g}' + ('' if good else ' WRONG' if typed != '47,5' or b.value() != 10. else ' (not taken)'))
    print(f'{cls.__name__:24}', ' | '.join(said))
sys.stdout.flush(); os._exit(0)
