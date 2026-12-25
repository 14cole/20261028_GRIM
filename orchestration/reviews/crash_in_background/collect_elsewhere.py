"""Does GRIM end with an access violation when Python's garbage collector frees a Qt class in a background thread?

    collect_elsewhere.py CHECKOUT PART [SECONDS]

PART
dialog     the dialog for a table that GRIM can't recognize, opened and closed as the Datasets tab does it; a background thread collects meanwhile
kept       the same, but every class that the dialog's function made is kept alive: nothing is left for the collector
here       the same as dialog, collected in the main thread
plain      a small dialog of its own class each time, without GRIM
Prints the number of rounds from time to time, so that the last one shows how far a crashed run got.
"""
import faulthandler
import gc
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
faulthandler.enable()
tree, part, seconds = Path(sys.argv[1]).resolve(), sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 40.
sys.path[:0] = [str(tree), str(tree / 'tools/GHOST')]
gc.disable()                                                    # only the thread below collects
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QLabel, QLineEdit, QMainWindow, QPushButton, QVBoxLayout

app = QApplication.instance() or QApplication([])
folder = Path(tempfile.mkdtemp())
table = folder / 'table.csv'
table.write_text('freq,angle one,angle two,level\n' + ''.join(f'{f},{a},0,{f * a}\n' for f in (8, 9, 10) for a in range(5)), encoding='utf-8')
window, kept, rounds, collected, stop = QMainWindow(), [], [0], [0], threading.Event()
window.show()


def collector():
    while not stop.is_set():
        if part != 'here':
            collected[0] += gc.collect() > 0
        time.sleep(.001)


def make():
    if part == 'plain':
        class Local(QDialog):
            def __init__(self):
                super().__init__(window)
                layout = QVBoxLayout(self)
                self.box = QComboBox(); self.box.addItems(['a', 'b']); self.box.currentIndexChanged.connect(self.changed)
                self.edit = QLineEdit(); self.edit.textChanged.connect(lambda _text: self.changed(0))
                for part_ in (QLabel('text'), self.box, self.edit, QPushButton('OK', clicked=self.accept)):
                    layout.addWidget(part_)

            def changed(self, _index):
                self.setWindowTitle(self.box.currentText() + self.edit.text())
        return Local()
    from GRIM_Backend.ui.table_import import create_table_import_dialog
    return create_table_import_dialog(window, str(table))


thread = threading.Thread(target=collector, daemon=True)
thread.start()
end, told = time.monotonic() + seconds, 0


def step():
    """One dialog: made, shown, closed. The event loop deletes it after this returns, as in GRIM."""
    global told
    dialog = make()
    if part == 'kept':
        kept.append(type(dialog))
    dialog.show()
    for _ in range(3):
        app.processEvents()
    dialog.close()
    dialog.deleteLater()
    del dialog
    if part == 'here' and rounds[0] % 3 == 0:
        collected[0] += gc.collect() > 0
    rounds[0] += 1
    if rounds[0] - told >= 100:
        told = rounds[0]
        print(f'{part}: {told} rounds, {collected[0]} collections freed something', flush=True)
    if time.monotonic() > end:
        app.quit()


timer = QTimer(); timer.timeout.connect(step); timer.start(2)
app.exec()
stop.set(); thread.join()
print(f'{part}: finished after {rounds[0]} rounds, {collected[0]} collections freed something', flush=True)
os._exit(0)
