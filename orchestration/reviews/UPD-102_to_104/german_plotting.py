"""The number boxes of Plotting with a German system setting: the boxes as the tab makes them, Enter without typing, and a decimal typed with a comma or a point."""
import os, sys
from PySide6.QtCore import QLocale, Qt
language = sys.argv[1] if len(sys.argv) > 1 else 'German'
QLocale.setDefault(QLocale(getattr(QLocale.Language, language)))
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
app = QApplication([])
from GRIM_Backend.ui.iq_analysis import _NumberSpin, IQControls
from GRIM_Backend.ui.engineering_analysis import CompactNumberSpin
from GRIM_Backend.ui.widgets import PlotNumberSpin
page = IQControls(); page.show()
def one(name, box, value):
    said = []
    for typed in (None, str(value), str(value).replace('.', ',')):
        box.setValue(value); box.setFocus(); shown = box.text()
        if typed: box.lineEdit().selectAll(); QTest.keyClicks(box, typed)
        QTest.keyClick(box, Qt.Key.Key_Return); app.processEvents(); said.append(f'{"typed " + typed if typed else "Enter alone"} -> {box.value():g}{"" if abs(box.value()-value) < 1e-9 else " WRONG"}')
    print(f'{name:38} shows {shown!r}: ', ' | '.join(said), flush=True)
for name in ('phase_offset', 'delay_ns', 'coordinate'):
    box = getattr(page, name, None)
    if box is not None: box.setEnabled(True); print(name, 'range', box.minimum(), box.maximum(), 'decimals', box.decimals()); one('IQ ' + name, box, 2.5 if box.maximum() >= 25 else .5)
for cls in (_NumberSpin, CompactNumberSpin, PlotNumberSpin):
    box = cls(); box.setDecimals(4); box.setRange(-1000, 1000); box.show(); one(cls.__name__, box, -12.5)
os._exit(0)
