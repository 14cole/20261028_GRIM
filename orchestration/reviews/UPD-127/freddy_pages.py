"""UPD-127: every page of FREDDY in one theme, inside GRIM, and the colors of fields and buttons that are switched off.

    WORK=EMPTY_FOLDER python freddy_pages.py CHECKOUT FOLDER "Windows Classic"
"""
import os
import sys
from collections import Counter
from pathlib import Path

tree, folder, theme = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
sys.path[:0] = [str(tree), str(tree / 'tools' / 'GHOST'), str(Path(__file__).resolve().parents[1] / 'UPD-024_to_028')]
import window as kit
from PySide6 import QtGui, QtWidgets

folder.mkdir(parents=True, exist_ok=True)
main = kit.open_window()
main._confirm_python_script_close = lambda *_: True
main._apply_application_palette(theme, persist=False)
tabs = main.main_tabs
off = Counter()


def note(where):
    for w in main.findChildren(QtWidgets.QWidget):
        if w.isVisible() and not w.isEnabled() and isinstance(w, (QtWidgets.QAbstractButton, QtWidgets.QLineEdit, QtWidgets.QComboBox, QtWidgets.QAbstractSpinBox, QtWidgets.QLabel)):
            role = QtGui.QPalette.ColorRole.ButtonText if isinstance(w, (QtWidgets.QPushButton, QtWidgets.QToolButton, QtWidgets.QComboBox)) else (
                QtGui.QPalette.ColorRole.WindowText if isinstance(w, (QtWidgets.QLabel, QtWidgets.QCheckBox, QtWidgets.QRadioButton)) else QtGui.QPalette.ColorRole.Text)
            kind = next(k for k in ('QPushButton', 'QToolButton', 'QCheckBox', 'QRadioButton', 'QLineEdit', 'QComboBox', 'QAbstractSpinBox', 'QLabel') if isinstance(w, getattr(QtWidgets, k)))
            off[where, kind, w.palette().color(QtGui.QPalette.ColorGroup.Disabled, role).name()] += 1


for i in range(tabs.count()):
    tabs.setCurrentIndex(i)
    kit.settle(main, .8)
    if tabs.tabText(i) == 'FREDDY':
        gui = main.freddy_integration.workspace
        for k, name in enumerate(gui._mode_labels):
            gui._select_mode(k)
            kit.settle(main, .4)
            main.grab().save(str(folder / f'{k:02d} {name.replace("/", "-")}.png'))
            note(f'FREDDY')
    else:
        note(tabs.tabText(i))
for (where, kind, color), count in sorted(off.items()):
    print(f'{where}: {count} x {kind} switched off, text {color}')
sys.stdout.flush()
os._exit(0)
