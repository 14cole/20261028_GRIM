"""The Round button: what the results are called, and do their axes have as many decimals as their name says? The dialog is the real one.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-105/round_names.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent.parent / 'checks'), str(HERE.parent / 'UPD-024_to_028')]
from probe_kit import leave
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from window import *

window = open_window(1200, 800)
azimuths = np.array([0.12345, 10.98765, 20.55555])
add(window, RcsGrid(azimuths, [0.], [9.87654], ['VV'], np.ones((3, 1, 1, 1), complex), units=UNITS), 'plate')
wrong = 0
for decimals in (0, 1, 2, 5):
    choose_rows(window, 0)

    def answer():
        dialog = QApplication.activeModalWidget()
        dialog._spin.setValue(decimals)
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
    before = window.table.rowCount()
    QTimer.singleShot(200, answer)
    window.btn_round.click()
    until = time.time() + 10
    while time.time() < until and window.table.rowCount() == before:
        settle(window, .05)
    row = window.table.rowCount() - 1
    texts = [window.table.item(row, column).text() for column in range(window.table.columnCount()) if window.table.item(row, column)]
    stored = window.table.item(row, 0).data(Qt.UserRole)
    named = next(text for text in texts if 'Round' in text)
    told = re.search(r'\[Round (\d+) decimals?\]', named)
    right = told is not None and int(told.group(1)) == decimals and ('decimals' in named) == (decimals != 1) and hasattr(stored, 'azimuths') and np.allclose(stored.azimuths, np.round(azimuths, decimals), atol=1e-6)
    wrong += not right
    print('right' if right else 'WRONG', decimals, texts, getattr(stored, 'azimuths', None), flush=True)
print(wrong, 'wrong')
leave(0)
