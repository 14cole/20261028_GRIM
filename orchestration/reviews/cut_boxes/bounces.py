"""Every text of the PO Solver tab while the bounces are shown, in all four themes, also when the theme changes in the smallest window.

    ../UPD-024_to_028/run.sh CHECKOUT ../cut_boxes/bounces.py
"""
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from all_texts import cut, path_of
from PySide6.QtWidgets import QAbstractButton, QAbstractSpinBox, QComboBox, QLabel, QLineEdit
from window import app, open_window, settle, work
from tests.test_assembly_features import box, write_stl

parts = [box(size) + place for size, place in (((1., 3., .5), (0., 0., 0.)), ((.2, .3, 1.5), (0., 1., .9)), ((1.5, .2, .1), (0., -1., .6)))]
write_stl(work / 'steps.stl', np.concatenate(parts))                                # steps, so that rays bounce several times
window = open_window(1550, 900)
themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .2)
page, wrong, seen = window.po_solver.workspace, 0, set()
page.units.setCurrentIndex(page.units.findData('meters'))
page.mesh.set_path(str(work / 'steps.stl')); page.mesh.editing_finished.emit()
settle(window, 1.)
page.bounce_row.wanted.setChecked(True)
end = time.monotonic() + 60
while not page.bounce_row.least.count() and time.monotonic() < end:
    settle(window, .1)
print('the box "Rays with" says', [page.bounce_row.least.itemText(k) for k in range(page.bounce_row.least.count())])


def look(where):
    global wrong
    for kind in (QComboBox, QAbstractSpinBox, QLineEdit, QAbstractButton, QLabel):
        for widget in page.findChildren(kind):
            if widget.isVisible() and not widget.visibleRegion().isEmpty() and not isinstance(widget.parentWidget(), (QAbstractSpinBox, QComboBox)):
                seen.add(id(widget))
                for text, need, room in cut(widget):
                    if text == str(work / 'steps.stl') or widget is page.plot.readout:              # the name of a file, and the text that may be cut
                        continue
                    wrong += 1
                    print(f'   WRONG {where}: {path_of(widget)} | {type(widget).__name__} | {text[:60]!r} needs {need} px, has {room}')


for wide in (True, False):
    for theme in [*themes, themes[0]]:
        if not wide:                                    # the theme changes while the window is as small as it gets
            window.resize(400, 300); settle(window, .3)
        theme.trigger(); settle(window, .3)
        if wide:
            window.resize(1550, 900); settle(window, .3)
        look(f'{theme.text()}, {window.width()} x {window.height()}')
        window.resize(400, 300); settle(window, .3)
        look(f'{theme.text()}, smallest, {window.width()} x {window.height()}')
        window.grab().save(str(Path(os.environ.get('PICTURES', work)) / f'bounces {theme.text()}.png'))
print(f'{len(seen)} boxes, buttons, labels and fields looked at:', 'ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
