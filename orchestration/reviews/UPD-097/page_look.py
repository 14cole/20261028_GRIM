"""The Interference page, the parts list and the page of a wing in all themes, in a small and in a large window: is any text cut?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/page_look.py [PICTURE_FOLDER]
"""
import faulthandler
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 100)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parent / 'UPD-093')]
import numpy as np
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QAbstractButton, QCheckBox, QLabel, QMessageBox, QTableWidget
from window import app, open_window, settle
from tests import test_assembly_features as shared

pictures = Path(sys.argv[1]) if len(sys.argv) > 1 else None
wrong, errors = 0, []
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-3:])), print('ERROR', errors[-1], flush=True))
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


v = Vehicle(); v.setUp(); D = v.dir
body = v.body('body.grim', np.arange(0., 360., 15.))
window = open_window(1500, 950); settle(window, .3)
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .3)
space, panel = window.assembly_workspace, window.feature_assembly_panel; results, page = space.response_comparison, space.interference_page


def wait():
    end, quiet = time.monotonic() + 40, 0
    while quiet < 20 and time.monotonic() < end:
        app.processEvents(); quiet = 0 if panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active() or results._thread is not None else quiet + 1; time.sleep(.003)


def choose(picker, path):
    picker.set_path(str(path)); picker.editing_finished.emit(); wait()


for combo in (panel.coordinate_units, panel.surface_units):
    combo.setCurrentIndex(combo.findData('meters'))
choose(panel.base_picker, body); choose(panel.surface_picker, D / 'box.stl'); choose(panel.line_csv_picker, D / 'lines.csv')
for name, side in (('Main wing on the left', -1), ('Main wing on the right', 1)):
    panel.add_wing([str(D / 'wing.geo')], name); leaf = panel.wing_page
    leaf.geometry_units.setCurrentIndex(leaf.geometry_units.findData('meters')); leaf.table.item(0, 1).setText(f'{side * .22}, -0.02, 0'); leaf.table.item(0, 2).setText(f'{side * .4}, -0.05, 0'); wait()


def cut():
    """Texts of the tab that have less room than they need."""
    found = []
    for kind in (QAbstractButton, QLabel):
        for w in space.findChildren(kind):
            if not w.isVisible() or not w.text().strip() or w.visibleRegion().isEmpty():
                continue
            wraps = isinstance(w, QLabel) and w.wordWrap(); need, has = w.sizeHint(), w.size()
            short = (w.heightForWidth(has.width()) > has.height() + 1) if wraps else need.width() > has.width() + 1 or need.height() > has.height() + 2
            if short:
                found.append((w.text()[:50], (need.width(), need.height()), (has.width(), has.height())))
    for t in space.findChildren(QTableWidget):
        if not t.isVisible():
            continue
        head = t.horizontalHeader(); measure = head.fontMetrics()
        for c in range(t.columnCount()):
            name = t.horizontalHeaderItem(c).text() if t.horizontalHeaderItem(c) else ''
            if not t.isColumnHidden(c) and measure.horizontalAdvance(name) > head.sectionSize(c) - 6:
                found.append((f'column {name}', measure.horizontalAdvance(name), head.sectionSize(c)))
            for r in range(t.rowCount()):
                item = t.item(r, c)
                if item is not None and not t.isColumnHidden(c) and t.fontMetrics().horizontalAdvance(item.text()) > head.sectionSize(c) - 6:
                    found.append((f'cell {item.text()[:40]}', t.fontMetrics().horizontalAdvance(item.text()), head.sectionSize(c)))
    return found


themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
print('themes:', [theme.text() for theme in themes])
for size in ((1500, 950), (1280, 720)):
    window.resize(*size); settle(window, .3)
    for theme in themes:
        theme.trigger(); settle(window, .3)
        for k, state in enumerate(('before the first build', 'after a build') if page.parts is None else ('after a build',)):
            if k:
                panel.build_button.click(); wait()
            space.viewer_tabs.setCurrentWidget(page); [app.processEvents() for _ in range(20)]
            missing = cut(); fit = page.canvas.isVisible() and page.canvas.height() >= 180 or page.parts is None
            say(not missing and fit, f'{size[0]} x {size[1]}, {theme.text()}, {state}: cut {missing[:4]}; picture {page.canvas.height() if page.parts else "–"} px high, table {page.table.height()} px for {page.table.rowCount()} rows')
            if pictures:
                pictures.mkdir(parents=True, exist_ok=True); window.grab().save(str(pictures / f'{size[0]}_{theme.text()}_{state}.png'.replace(' ', '_')))
say(not errors, f'errors that the window met: {errors[:2]}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG'); sys.stdout.flush(); os._exit(0)
